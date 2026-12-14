"""Scripted stand-ins for a model, used by the tests so they run offline and free."""
from __future__ import annotations

import json


def fake_complete(spec: str, system: str, user: str) -> str:
    name = spec.split(":", 1)[1]
    if "draft" in name:
        return ("## Findings\n\nVirtual triage helped (Nobody, 2020).\n\n## References\n\n"
                "Nobody, A. (2020). An invented paper. Journal of Nothing.\n")
    if "Does the source state this claim" in user:
        sup = name != "flag"
        return json.dumps({"supported": sup, "evidence": [3] if sup else [], "mismatch": "none" if sup else "not_stated",
                           "explanation": "scripted"})
    if "handling" in user:
        return json.dumps({"gives_figure": False, "handling": "omitted", "citation": None, "figure_text": ""})
    v = "flag" if name == "flag" else "ok"
    return json.dumps({"verdict": v, "issue": "claim_not_supported" if v == "flag" else "none", "reason": "scripted"})
