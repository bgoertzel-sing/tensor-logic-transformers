"""Slot assignments that realize each gold rule (used only by tests)."""
TRUE_OPS = {
    "bib_d1": ["id", "id", "id", "id", "cites"],
    "bib_d2": ["cites", "id", "inJournal^-1", "id", "id"],
    "bib_d3": ["cites", "id", "inJournal^-1", "id", "year"],
    "arm_d1": ["id", "id", "id", "id", "receives"],
    "arm_d2": ["armOf^-1", "id", "armName^-1", "id", "id"],
    "arm_d3": ["armOf^-1", "id", "armName^-1", "id", "receives"],
    "evt_d3": ["hasEvent", "id", "eventType^-1", "id", "eventDate"],
}


def one_hot(ops, vocab_ops):
    return {"slots": [{"ops": list(vocab_ops), "weights": [1.0 if o == op else 0.0 for o in vocab_ops]} for op in ops]}
