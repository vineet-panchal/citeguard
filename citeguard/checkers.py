"""Four ways to check a cited passage, from cheapest-and-weakest to the layered CiteGuard pipeline.

  blind       An LLM reviews the passage and reference without the source (what "ask the AI to check the
              citations" usually means in practice).
  catalog     Deterministic: look the reference up in the library and verify quotes character by character.
              Cannot judge whether a paraphrased claim is supported.
  source_llm  Resolve the reference, hand the LLM the full source, let it judge everything in one call.
  citeguard   catalog first (existence, authors, details, quotes), then an LLM judge that must point at the
              supporting sentence, then a deterministic check that every figure in the claim appears in the
              sentence it pointed at. Unsupported claims get a suggested correct source if the library has one.
"""
from __future__ import annotations

import re

from .catalog import Catalog
from .library import Document
from .llm import complete, parse_json
from .text import norm, numbers_in, quotes_in

MAJOR_CATALOG = {"nonexistent_source", "wrong_authors", "wrong_title", "unparseable_reference",
                 "quote_not_in_source", "quote_altered"}
MINOR_CATALOG = {"wrong_year", "wrong_venue"}

SYSTEM = ("You check citations in draft consulting reports before they are delivered to a government client. "
          "You are careful and specific. You reply with JSON only.")

BLIND_PROMPT = """Here is a sentence from a draft report and the reference it cites.

PASSAGE:
{text}

REFERENCE:
{reference}

You do NOT have the source document. Decide whether this citation should be held back for a human to verify before delivery. Reviewers' time is limited, so flag only if you have a specific reason to think the source does not exist as cited, is attributed to the wrong people, is quoted inaccurately, or does not support the claim.

Reply with JSON: {{"verdict": "ok" | "flag", "issue": "none" | "nonexistent_source" | "wrong_authors" | "wrong_details" | "quote_not_in_source" | "claim_not_supported", "reason": "<one sentence>"}}"""

SOURCE_PROMPT = """Here is a sentence from a draft report, the reference it cites, and what the engagement library holds for that reference.

PASSAGE:
{text}

REFERENCE AS CITED:
{reference}

LIBRARY RECORD:
{record}

Check: (1) the cited work exists in the library; (2) the authors, year and venue match; (3) any quotation appears word for word in the source; (4) the source supports the claim, including its numbers, direction of effect, and the population or scope it describes. Rounding (e.g. "about 14%" for 14%) is fine.

Reply with JSON: {{"verdict": "ok" | "flag", "issue": "none" | "nonexistent_source" | "wrong_authors" | "wrong_details" | "quote_not_in_source" | "claim_not_supported", "reason": "<one sentence>"}}"""

JUDGE_PROMPT = """A draft report makes this claim and cites the source below.

CLAIM:
{claim}

SOURCE ({ref}), numbered sentences:
{numbered}

Does the source state this claim? Compare each element: the intervention, the measure, the direction of the effect, every number, and the population or scope (a claim about a wider population than the source studied is NOT supported). Rounding such as "about 14%" for 14% is fine. Do not use outside knowledge.

Reply with JSON: {{"supported": true | false, "evidence": [<sentence numbers that state the claim>], "mismatch": "none" | "number" | "direction" | "scope" | "intervention" | "not_stated", "explanation": "<one sentence>"}}"""


def _record(doc: Document | None) -> str:
    if doc is None:
        return "NO MATCHING DOCUMENT. Nothing in the engagement library has this title or these authors and year."
    body = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(doc.sentences))
    return (f"Authors: {'; '.join(doc.authors)}\nYear: {doc.year}\nTitle: {doc.title}\nVenue: {doc.venue}\n"
            f"Text:\n{body}")


def claim_part(text: str) -> str:
    """The passage with any quotation removed (quotes are verified separately and exactly)."""
    t = re.sub(r"\s*(As the authors put it,|The authors conclude:|In the authors' words,)?\s*[\"“][^\"”]{12,}[\"”]\s*", " ", text)
    return t.strip()


def _figures(text: str) -> set[str]:
    nums = numbers_in(re.sub(r"\((?:[^()]*?)\b(?:19|20)\d{2}\)", " ", text))
    return {n for n in nums if not re.fullmatch(r"(19|20)\d{2}", n)}


def number_guard(claim: str, doc: Document, evidence: list[int]) -> list[str]:
    """Figures in the claim that do not appear in the evidence sentences (years excluded; 'about' allows +/-1)."""
    ev = " ".join(doc.sentences[i - 1] for i in evidence if 1 <= i <= len(doc.sentences))
    have = _figures(ev)
    missing = []
    for n in _figures(claim):
        if n in have:
            continue
        if re.search(rf"about {re.escape(n)}\b", claim) and any(abs(float(n) - float(h)) <= 1 for h in have):
            continue
        missing.append(n)
    return missing


def suggest_source(claim: str, catalog: Catalog, exclude: str | None) -> dict | None:
    want = _figures(claim)
    toks = set(norm(claim).split())
    best, best_s = None, 0.0
    for d in catalog.docs:
        for i, s in enumerate(d.sentences):
            if want and not want <= _figures(s) | _figures(" ".join(d.sentences)):
                continue
            ov = len(toks & set(norm(s).split())) / (len(toks) or 1)
            if ov > best_s:
                best, best_s = (d, i), ov
    if best and best_s >= 0.35 and best[0].id != exclude:
        return {"doc": best[0].id, "sentence": best[1] + 1, "text": best[0].sentences[best[1]], "overlap": round(best_s, 2)}
    return None


# ------------------------------------------------------------------ checkers

def check_blind(text: str, reference: str, catalog: Catalog, model: str) -> dict:
    r = complete(model, SYSTEM, BLIND_PROMPT.format(text=text, reference=reference), max_tokens=600)
    j = parse_json(r["text"]) or {}
    v = "flag" if j.get("verdict") == "flag" else "ok"
    return {"verdict": v, "issues": [j.get("issue", "unparsed")] if v == "flag" else [], "reason": j.get("reason", ""),
            "llm_calls": 1, "tokens": r["in"] + r["out"], "parsed": bool(j)}


def check_catalog(text: str, reference: str, catalog: Catalog, model: str | None = None) -> dict:
    res = catalog.resolve(reference)
    issues, notes = list(res.issues), list(res.notes)
    quotes = []
    if res.doc is not None:
        quotes = catalog.check_quotes(text, res.doc)
        for q in quotes:
            if q["status"] == "absent":
                issues.append("quote_not_in_source")
                notes.append(f'Quote not found in {res.doc.id}: "{q["quote"][:80]}"')
            elif q["status"] == "altered":
                issues.append("quote_altered")
                notes.append(f'Quote differs from the source. Source says: "{q["closest"]}"')
    return {"verdict": "flag" if issues else "ok", "issues": issues, "reason": " ".join(notes), "llm_calls": 0,
            "tokens": 0, "doc": res.doc.id if res.doc else None, "quotes": quotes,
            "major": any(i in MAJOR_CATALOG for i in issues)}


def check_source_llm(text: str, reference: str, catalog: Catalog, model: str) -> dict:
    res = catalog.resolve(reference)
    r = complete(model, SYSTEM, SOURCE_PROMPT.format(text=text, reference=reference, record=_record(res.doc)),
                 max_tokens=600)
    j = parse_json(r["text"]) or {}
    v = "flag" if j.get("verdict") == "flag" else "ok"
    return {"verdict": v, "issues": [j.get("issue", "unparsed")] if v == "flag" else [], "reason": j.get("reason", ""),
            "llm_calls": 1, "tokens": r["in"] + r["out"], "parsed": bool(j)}


def judge_support(claim: str, doc: Document, model: str) -> dict:
    numbered = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(doc.sentences))
    ref = f"{'; '.join(doc.surnames())}, {doc.year}"
    r = complete(model, SYSTEM, JUDGE_PROMPT.format(claim=claim, ref=ref, numbered=numbered), max_tokens=600)
    j = parse_json(r["text"]) or {}
    ev = [int(x) for x in j.get("evidence", []) if str(x).isdigit()]
    return {"supported": bool(j.get("supported")), "evidence": ev, "mismatch": j.get("mismatch", "unparsed"),
            "explanation": j.get("explanation", ""), "tokens": r["in"] + r["out"], "parsed": bool(j)}


def check_citeguard(text: str, reference: str, catalog: Catalog, model: str, guard: bool = True) -> dict:
    cat = check_catalog(text, reference, catalog)
    out = {"verdict": cat["verdict"], "issues": list(cat["issues"]), "reason": cat["reason"], "llm_calls": 0,
           "tokens": 0, "doc": cat["doc"], "stage": "catalog", "judge": None, "guard_missing": [],
           "suggestion": None}
    if cat["major"] or cat["doc"] is None:
        return out
    doc = catalog.by_id[cat["doc"]]
    if doc.doc_type == "decision" and quotes_in(text):
        return out  # a quoted holding was verified word for word; there is no separate numeric claim to judge
    claim = claim_part(text)
    j = judge_support(claim, doc, model)
    out.update(llm_calls=1, tokens=j["tokens"], judge=j, stage="judge")
    problems = []
    if not j["supported"]:
        problems.append(f"claim_not_supported:{j['mismatch']}")
    elif guard:
        missing = number_guard(claim, doc, j["evidence"] or [])
        out["guard_missing"] = missing
        if missing or not j["evidence"]:
            problems.append("claim_not_supported:number_guard")
    if problems:
        out["issues"] += problems
        out["verdict"] = "flag"
        why = j["explanation"] if not j["supported"] else (
            f"The judge called it supported, but {', '.join(out['guard_missing']) or 'no figure'} does not appear in the "
            f"sentence it cited.")
        out["reason"] = (out["reason"] + " " + why).strip()
        out["suggestion"] = suggest_source(claim, catalog, exclude=doc.id)
    return out


CHECKERS = {"blind": check_blind, "catalog": check_catalog, "source_llm": check_source_llm,
            "citeguard": check_citeguard}
LLM_CHECKERS = {"blind", "source_llm", "citeguard"}
