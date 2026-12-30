"""A unit's competency sheet (ADR-023): which methods it masters, and how well.

Proficiency is a number in [0, 1] per method, and it *is* the unit's measured success on that
method's training ground — not a hand-set level. `train` moves it toward the latest measured score
(an exponential mean, so repeated training converges); a unit starts knowing nothing and earns
every number on a training ground. Pure and file-first (JSONL), per ADR-022's memory layer.
"""

import json


def _clamp(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


class CompetencySheet:
    """Per-unit `method_id -> proficiency in [0, 1]`."""

    def __init__(self, unit, proficiency=None):
        self.unit = unit
        self.proficiency = {k: _clamp(v) for k, v in (proficiency or {}).items()}

    def proficiency_of(self, method_id):
        """A unit that never trained a method has no proficiency in it: 0."""
        return self.proficiency.get(method_id, 0.0)

    def masters(self, method_id, threshold=0.7):
        return self.proficiency_of(method_id) >= threshold

    def train(self, method_id, score, *, alpha=0.5):
        """Train on one measured outcome (a score in [0, 1]); move proficiency toward it.

        The first time a method is trained, proficiency becomes the measured score; after that it
        is an exponential mean, so a unit that trains a method repeatedly converges on its true
        success rate rather than swinging on the last run.
        """
        score = _clamp(score)
        if method_id in self.proficiency:
            current = self.proficiency[method_id]
            updated = (1 - alpha) * current + alpha * score
        else:
            updated = score
        self.proficiency[method_id] = _clamp(updated)
        return self.proficiency[method_id]

    def mastered(self, threshold=0.7):
        """The method ids this unit masters, in id order."""
        return sorted(m for m, p in self.proficiency.items() if p >= threshold)

    def to_record(self):
        return {"unit": self.unit, "proficiency": self.proficiency}

    @classmethod
    def from_record(cls, record):
        return cls(record["unit"], record.get("proficiency"))


def train_on_playbook(sheet, playbook, *, terrain=None):
    """Train a unit on the playbook: for each graduated tactic (optionally only those on `terrain`),
    move the unit's proficiency toward the level the tactic reached on its training ground.

    This is the transmission the hierarchy is built on — once a tactic is in the playbook, any unit
    that needs it comes and trains, and its competency grows toward the mastered level. Pure.
    """
    for entry in playbook:
        if terrain is None or entry.get("terrain") == terrain:
            sheet.train(entry["method"], entry["proficiency"])
    return sheet


def load_sheets(path):
    """Read a JSONL file of competency sheets, one unit per line, into {unit: CompetencySheet}."""
    sheets = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            sheet = CompetencySheet.from_record(json.loads(line))
            sheets[sheet.unit] = sheet
    return sheets


def save_sheets(path, sheets):
    """Write competency sheets to a JSONL file, one unit per line, in unit order."""
    with open(path, "w", encoding="utf-8") as fh:
        for unit in sorted(sheets):
            fh.write(json.dumps(sheets[unit].to_record(), sort_keys=True) + "\n")
