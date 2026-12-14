"""Review a whole draft (markdown) against the engagement library: every cited sentence, every reference."""
from __future__ import annotations

import re

from .catalog import Catalog
from .checkers import check_catalog, claim_part, judge_support, number_guard, suggest_source, MAJOR_CATALOG
from .text import intext_citations, norm, parse_reference, split_sentences

_FIG = re.compile(r"(\$\s?\d[\d,.]*\s*(?:million|billion|k)?|\d+(?:\.\d+)?\s?(?:%|per cent|percent))", re.I)


def split_document(md: str) -> tuple[str, list[str]]:
    lines = md.splitlines()
    for i, l in enumerate(lines):
        if re.match(r"^\s*(#+\s*|\*\*)?(references|works cited|sources)\b", l.strip(), re.I):
            refs = [re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", x).strip() for x in lines[i + 1:] if x.strip()]
            refs = [r for r in refs if not r.startswith("#")]
            return "\n".join(lines[:i]), refs
    return md, []


def body_sentences(body: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if not para or para.startswith("#"):
            continue
        para = re.sub(r"^\s*[-*]\s+", "", para, flags=re.M).replace("\n", " ")
        out.extend(split_sentences(para))
    return out


def review_document(md: str, catalog: Catalog, model: str) -> dict:
    body, refs = split_document(md)
    parsed = []
    for r in refs:
        p = parse_reference(r)
        parsed.append((r, p))
    ref_checks = []
    for r, p in parsed:
        c = check_catalog("", r, catalog)
        ref_checks.append({"reference": r, "issues": c["issues"], "doc": c["doc"], "reason": c["reason"]})
    sentences = []
    cited_refs = set()
    for s in body_sentences(body):
        cites = intext_citations(s)
        figs = _FIG.findall(s)
        if not cites:
            if figs:
                sentences.append({"sentence": s, "verdict": "flag", "issues": ["unsourced_figure"],
                                  "reason": "Gives a figure without a citation.", "cites": []})
            continue
        entry = {"sentence": s, "cites": [], "issues": [], "reason": "", "verdict": "ok", "suggestion": None}
        docs = []
        for sur, yr in cites:
            match = None
            for k, (r, p) in enumerate(parsed):
                if p and p["year"] == yr and p["surnames"] and norm(p["surnames"][0]) == norm(sur):
                    match = k
                    break
            if match is None:
                entry["issues"].append("not_in_reference_list")
                entry["reason"] += f" ({sur}, {yr}) has no entry in the reference list."
                entry["cites"].append({"cite": f"{sur}, {yr}", "reference": None})
                continue
            cited_refs.add(match)
            r, _ = parsed[match]
            c = check_catalog(s, r, catalog)
            entry["cites"].append({"cite": f"{sur}, {yr}", "reference": r, "doc": c["doc"], "issues": c["issues"]})
            entry["issues"] += c["issues"]
            if c["reason"]:
                entry["reason"] += " " + c["reason"]
            if c["doc"] and not c["major"]:
                docs.append(catalog.by_id[c["doc"]])
        if docs:
            claim = claim_part(s)
            verdicts = []
            for d in docs:
                j = judge_support(claim, d, model)
                miss = number_guard(claim, d, j["evidence"]) if j["supported"] else []
                verdicts.append((j, miss, d))
            entry["judge"] = [{"doc": d.id, **j, "guard_missing": m} for j, m, d in verdicts]
            if not any(j["supported"] and not m for j, m, _ in verdicts):
                if len(docs) > 1 and all(j["supported"] for j, _, _ in verdicts):
                    pass  # each source supports part of a combined sentence; leave it to a human
                else:
                    entry["issues"].append("claim_not_supported")
                    entry["reason"] += " " + "; ".join(j["explanation"] for j, _, _ in verdicts)
                    entry["suggestion"] = suggest_source(claim, catalog, exclude=docs[0].id)
        if entry["issues"]:
            entry["verdict"] = "flag"
        entry["reason"] = entry["reason"].strip()
        sentences.append(entry)
    uncited = [parsed[k][0] for k in range(len(parsed)) if k not in cited_refs]
    return {"references": ref_checks, "sentences": sentences, "uncited_references": uncited}


def review_markdown(rep: dict, title: str = "CiteGuard review") -> str:
    flags = [s for s in rep["sentences"] if s["verdict"] == "flag"]
    bad_refs = [r for r in rep["references"] if r["issues"]]
    L = [f"# {title}", "",
         f"**{len(flags)} of {len(rep['sentences'])} checked sentences flagged; "
         f"{len(bad_refs)} of {len(rep['references'])} references have problems.**", ""]
    if bad_refs:
        L += ["## References", ""]
        for r in bad_refs:
            L.append(f"- ❌ {r['reference']}  \n  {', '.join(r['issues'])}: {r['reason']}")
        L.append("")
    L += ["## Sentences", ""]
    for s in rep["sentences"]:
        mark = "❌" if s["verdict"] == "flag" else "✅"
        L.append(f"- {mark} {s['sentence']}")
        if s["verdict"] == "flag":
            L.append(f"  - **{', '.join(dict.fromkeys(s['issues']))}**: {s['reason']}")
            if s.get("suggestion"):
                g = s["suggestion"]
                L.append(f"  - Possible source: `{g['doc']}`, sentence {g['sentence']}: \"{g['text']}\"")
    if rep["uncited_references"]:
        L += ["", "## Listed but never cited", ""] + [f"- {r}" for r in rep["uncited_references"]]
    return "\n".join(L) + "\n"


def is_major(issue: str) -> bool:
    return issue in MAJOR_CATALOG or issue.startswith("claim_not_supported") or issue == "not_in_reference_list"
