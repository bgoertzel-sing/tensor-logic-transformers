"""Keeps held-out files closed until the checks of proposal part (f) have passed for this base.

An audit hook sees every file the process opens for reading, whichever library opens it. A path under <data>/heldout is refused unless
unlock() has accepted the pass file: status "pass", the same config and data, and every run file unchanged. The first
unlock leaves a mark; after it no training or check of that base can run again.
"""
import hashlib
import json
import os
import sys

_state = {"installed": False, "unlocked": set()}
HELDOUT = "heldout"


class HeldoutClosed(PermissionError):
    pass


def heldout_dir(data):
    return os.path.join(data, HELDOUT)


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _reads(mode, flags):
    """Writing a held-out file (its makers do) is allowed; reading it is not."""
    if isinstance(mode, str):
        return "r" in mode or "+" in mode
    return not isinstance(flags, int) or flags & os.O_ACCMODE != os.O_WRONLY


def _hook(event, args):
    if event != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    if not _reads(*(list(args[1:3]) + [None, None])[:2]):
        return
    parts = os.path.realpath(os.fsdecode(args[0])).split(os.sep)
    if HELDOUT in parts:
        root = os.sep.join(parts[:parts.index(HELDOUT)])
        if root not in _state["unlocked"]:
            raise HeldoutClosed("held-out files are closed: the checks before held-out data have not passed")


def install():
    if not _state["installed"]:
        sys.addaudithook(_hook)
        _state["installed"] = True


def gate_path(work, base):
    return os.path.join(work, f"gate-{base}.json")


def mark_path(work, base):
    return os.path.join(work, f"heldout-opened-{base}.json")


def refuse_after_heldout(work, base):
    if os.path.exists(mark_path(work, base)):
        raise HeldoutClosed(f"{base}: held-out data was already opened; nothing may be trained or checked again")


def unlock(work, base, data, config_sha):
    """Checks the pass file, then opens the held-out folder of `data` for this process."""
    p = gate_path(work, base)
    if not os.path.exists(p):
        raise HeldoutClosed(f"{base}: no result of the checks; run `check` first")
    with open(p) as f:
        gate = json.load(f)
    if gate["status"] != "pass":
        raise HeldoutClosed(f"{base}: the checks did not pass: {gate['stops']}")
    if gate["config_sha"] != config_sha:
        raise HeldoutClosed(f"{base}: the config changed after the checks")
    for rel, sha in gate["files"].items():
        root = data if rel in ("train.jsonl", "manifest.json") else work
        if sha_file(os.path.join(root, rel)) != sha:
            raise HeldoutClosed(f"{base}: {rel} changed after the checks")
    if not os.path.exists(mark_path(work, base)):
        with open(mark_path(work, base), "w") as f:
            json.dump({"gate_sha": sha_file(p)}, f)
    _state["unlocked"].add(os.path.realpath(data))
    return gate

