"""One interface for BioGPT and Pythia 410M: lower layers, upper layers, yes-minus-no score, low-rank updates.

The Hugging Face model is split into two copies that share its weights. `lower` stops after `layer` layers, before the
final norm. `upper` starts from those states. BioGPT adds its learned positions before layer 1, so `upper` must not add
them again. Padding is on the right: a causal model's states don't depend on what follows.
"""
import copy
import hashlib
import re

import torch
from torch import nn


class WordTokenizer:
    """For tiny random models only: every word or sign gets a fixed id from its hash. Needs no download."""

    def __init__(self, vocab):
        self.vocab = vocab

    def encode(self, text):
        return [2 + int(hashlib.sha256(w.encode()).hexdigest(), 16) % (self.vocab - 2)
                for w in re.findall(r"\w+|[^\w\s]", text.lower())]

    yes_no = (0, 1)


class HFTokenizer:
    def __init__(self, name, revision):
        from transformers import AutoTokenizer
        self.t = AutoTokenizer.from_pretrained(name, revision=revision)
        ids = [self.encode(w) for w in (" yes", " no")]
        if any(len(i) != 1 for i in ids) or ids[0] == ids[1]:
            raise ValueError(f"{name}: 'yes' and 'no' are not one token each: {ids}")
        self.yes_no = (ids[0][0], ids[1][0])

    def encode(self, text):
        return self.t.encode(text, add_special_tokens=False)


class _NoPositions(nn.Module):
    def forward(self, *a, **k):
        return 0.0


def _part(core, layers, **swap):
    m = copy.copy(core)
    m._modules = dict(core._modules)
    m.layers = nn.ModuleList(layers)
    for name, mod in swap.items():
        assert name in m._modules, name
        setattr(m, name, mod)
    return m


def hf_config(spec):
    from transformers import BioGptConfig, GPTNeoXConfig
    c = spec["config"]
    common = dict(vocab_size=c["vocab"], hidden_size=c["width"], num_hidden_layers=c["layers"],
                  num_attention_heads=c["heads"], intermediate_size=4 * c["width"], max_position_embeddings=c["context"],
                  initializer_range=spec.get("init", 0.02))
    return BioGptConfig(**common) if spec["family"] == "biogpt" else GPTNeoXConfig(**common)


class Base:
    def __init__(self, name, spec, layer, device="cpu", meta=False):
        from transformers import AutoModelForCausalLM
        self.name, self.spec, self.device = name, spec, torch.device(device)
        c = spec["config"]
        self.width, self.context, self.layer, self.n_upper = c["width"], c["context"], layer, c["layers"] - layer
        if meta or spec["random"]:
            with torch.random.fork_rng(), torch.device("meta" if meta else "cpu"):
                torch.manual_seed(0)
                model = AutoModelForCausalLM.from_config(hf_config(spec))
            self.tok = WordTokenizer(c["vocab"])
        else:
            model = AutoModelForCausalLM.from_pretrained(spec["hf"], revision=spec["revision"], dtype=torch.float32)
            got = model.config
            if (got.hidden_size, got.num_hidden_layers) != (c["width"], c["layers"]):
                raise ValueError(f"{name}: the model does not have the shape in the config")
            self.tok = HFTokenizer(spec["hf"], spec["revision"])
        model.eval().requires_grad_(False)
        self.model = model if meta else model.to(self.device)
        core = model.biogpt if spec["family"] == "biogpt" else model.gpt_neox
        norm = "layer_norm" if spec["family"] == "biogpt" else "final_layer_norm"
        self.lower = _part(core, core.layers[:layer], **{norm: nn.Identity()})
        self.upper = _part(core, core.layers[layer:],
                           **({"embed_positions": _NoPositions()} if spec["family"] == "biogpt" else {}))
        out = model.get_output_embeddings()
        y, n = self.tok.yes_no
        self.readout = None if meta else (out.weight[y] - out.weight[n]).detach()
        self.bias = 0.0 if meta or out.bias is None else float(out.bias[y] - out.bias[n])

    @torch.no_grad()
    def states(self, ids):
        """Token ids [B, T] -> states after `layer` layers [B, T, width]."""
        return self.lower(input_ids=ids.to(self.device), use_cache=False).last_hidden_state

    def score(self, h, rows, cols):
        """States [B, T, width] -> yes-minus-no score at the (row, column) positions."""
        x = self.upper(inputs_embeds=h, use_cache=False).last_hidden_state
        return x[rows, cols] @ self.readout + self.bias

    def add_low_rank(self, rank, seed):
        """Low-rank updates on the attention inputs of the layers above `layer`. Returns their parameters."""
        names = ("q_proj", "v_proj") if self.spec["family"] == "biogpt" else ("query_key_value",)
        g, params = torch.Generator().manual_seed(seed), []
        for lay in self.upper.layers:
            att = lay.self_attn if self.spec["family"] == "biogpt" else lay.attention
            for n in names:
                m = LowRank(getattr(att, n), rank, g)
                setattr(att, n, m)
                params += [m.a, m.b]
        return params


class LowRank(nn.Module):
    def __init__(self, inner, rank, g):
        super().__init__()
        dev = inner.weight.device
        a = torch.empty(rank, inner.in_features, device=dev)
        if dev.type != "meta":
            a = (torch.randn(rank, inner.in_features, generator=g) / inner.in_features ** 0.5).to(dev)
        self.inner, self.a = inner, nn.Parameter(a)
        self.b = nn.Parameter(torch.zeros(inner.out_features, rank, device=dev))

    def forward(self, x):
        return self.inner(x) + (x @ self.a.t()) @ self.b.t()


def low_rank_count(spec, layer, rank):
    c = spec["config"]
    return (c["layers"] - layer) * 4 * c["width"] * rank  # q and v, or one fused map to 3 x width: both 4 x width
