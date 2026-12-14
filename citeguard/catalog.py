"""Deterministic checks against the engagement library: does the cited work exist, are the details right,
is the quote really in it? No model involved, so these checks are cheap, repeatable and explainable."""
from __future__ import annotations

from dataclasses import dataclass, field

from .library import Document
from .text import best_sentence_match, norm, parse_reference, quotes_in, ratio

TITLE_MATCH = 0.92     # at or above: same work
QUOTE_NEAR = 0.85      # at or above (but not exact): the quote was altered


@dataclass
class Resolution:
    status: str                    # found | not_found | unparsed
    doc: Document | None = None
    title_score: float = 0.0
    closest: str | None = None     # id of the closest document when not found
    issues: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


class Catalog:
    def __init__(self, docs: list[Document]):
        self.docs = docs
        self.by_id = {d.id: d for d in docs}

    def resolve(self, reference: str) -> Resolution:
        p = parse_reference(reference)
        if not p:
            return Resolution("unparsed", issues=["unparseable_reference"], notes=["Could not parse the reference."])
        scored = sorted(((ratio(p["title"], d.title), d) for d in self.docs), key=lambda x: -x[0])
        score, doc = scored[0]
        if score < TITLE_MATCH:
            # Title not found. Maybe the title is garbled but authors and year identify the work.
            want = {norm(s) for s in p["surnames"]}
            for d in self.docs:
                if d.year == p["year"] and {norm(s) for s in d.surnames()} == want:
                    return Resolution("found", d, score, issues=["wrong_title"],
                                      notes=[f"Authors and year match {d.id} but the title does not."])
            return Resolution("not_found", None, score, closest=doc.id, issues=["nonexistent_source"],
                              notes=[f"No work with this title is in the library (closest: {doc.id}, "
                                     f"title similarity {score:.2f})."])
        r = Resolution("found", doc, score)
        cited = [norm(s) for s in p["surnames"]]
        real = [norm(s) for s in doc.surnames()]
        if cited != real:
            r.issues.append("wrong_authors")
            r.notes.append(f"Cited authors {', '.join(p['surnames'])}; the work is by {', '.join(doc.surnames())}.")
        if p["year"] != doc.year:
            r.issues.append("wrong_year")
            r.notes.append(f"Cited year {p['year']}; published {doc.year}.")
        if ratio(p["venue"], doc.venue) < 0.9:
            r.issues.append("wrong_venue")
            r.notes.append(f"Cited venue '{p['venue']}'; published in '{doc.venue}'.")
        return r

    @staticmethod
    def check_quotes(text: str, doc: Document) -> list[dict]:
        out = []
        for q in quotes_in(text):
            score, idx = best_sentence_match(q, doc.sentences)
            if score >= 0.999:
                status = "exact"
            elif score >= QUOTE_NEAR:
                status = "altered"
            else:
                status = "absent"
            out.append({"quote": q, "status": status, "score": round(score, 3), "sentence": idx,
                        "closest": doc.sentences[idx] if idx >= 0 else None})
        return out
