"""Extra analysis that needs no model calls: why correct passages get flagged (experiment 1), and deterministic
checks on the drafts (experiment 2). Writes results/main/FALSE_ALARMS.md and results/drafts/DRAFTS.md."""
import collections
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from citeguard.library import load_library  # noqa: E402
from citeguard.score import CHECKER_NAMES, MODEL_NAMES  # noqa: E402

CAUSAL = re.compile(r"associat|caus|observational", re.I)
CANNOT = re.compile(r"(cannot|can't|unable to|no way to) (be )?verif|without (access|the source)|not provided|no access", re.I)


def false_alarms():
    ps = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "data", "passages.jsonl"))}
    runs = [json.loads(l) for l in open(os.path.join(ROOT, "results", "main", "runs.jsonl"))]
    L = ["# Why correct passages get flagged", "",
         "Every flag on a passage the benchmark labels correct, sorted by the reason the checker gave.", "",
         "- **Causal wording**: the passage says an intervention *reduced* or *increased* something; the source says it "
         "was *associated with* the change, or the reviewer points to the observational design. A careful human "
         "reviewer might raise this too, so these are arguably not errors by the checker.",
         "- **Can't verify**: the checker says it has no way to check (only the no-source checker should say this).",
         "- **Other**: everything else, including the judge contradicting itself.", "",
         "| Checker | Model | Flags on 300 correct passages | Causal wording | Can't verify | Other |", "|---|---|---:|---:|---:|---:|"]
    for ck in ["blind", "source_llm", "citeguard"]:
        for m in sorted({r["model"] for r in runs if r["checker"] == ck}):
            fa = [r for r in runs if r["checker"] == ck and r["model"] == m and r["verdict"] == "flag"
                  and ps[r["pid"]]["label"] == "ok"]
            txt = lambda r: (r.get("judge") or {}).get("explanation") or r.get("reason") or ""
            causal = sum(bool(CAUSAL.search(txt(r))) for r in fa)
            cannot = sum(bool(CANNOT.search(txt(r))) and not CAUSAL.search(txt(r)) for r in fa)
            L.append(f"| {CHECKER_NAMES[ck]} | {MODEL_NAMES.get(m, m)} | {len(fa)} | {causal} | {cannot} | "
                     f"{len(fa) - causal - cannot} |")
    open(os.path.join(ROOT, "results", "main", "FALSE_ALARMS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def drafts():
    docs = load_library(os.path.join(ROOT, "data", "library.json"))
    nums = collections.defaultdict(set)
    for d in docs:
        for s in d.sentences:
            nums[d.topic] |= set(re.findall(r"\d+(?:\.\d+)?", s))
    dr = [json.loads(l) for l in open(os.path.join(ROOT, "results", "drafts", "drafts.jsonl"))]
    rv = {(r["topic"], r["condition"], r["model"], r["sample"]): r
          for r in map(json.loads, open(os.path.join(ROOT, "results", "drafts", "reviews.jsonl")))}
    agg = collections.defaultdict(collections.Counter)
    for d in dr:
        k = (d["model"], d["condition"])
        r = rv[(d["topic"], d["condition"], d["model"], d["sample"])]["review"]
        body = re.split(r"\n#+\s*References|\n\*\*References", d["draft"])[0]
        figs = re.findall(r"(\$\s?[\d,.]+|\d+(?:\.\d+)?\s?(?:%|per cent|percent|days|minutes))", body)
        vals = [re.findall(r"[\d.]+", f.replace(",", ""))[0].rstrip(".") for f in figs]
        a = agg[k]
        a["drafts"] += 1
        a["words"] += len(body.split())
        a["figures"] += len(figs)
        a["figures_not_in_library"] += sum(v not in nums[d["topic"]] for v in vals)
        a["references"] += len(r["references"])
        a["refs_not_in_library"] += sum("nonexistent_source" in x["issues"] for x in r["references"])
        a["refs_wrong_authors"] += sum("wrong_authors" in x["issues"] for x in r["references"])
        a["evidence_gap_tag"] += "[EVIDENCE GAP" in d["draft"]
        g = rv[(d["topic"], d["condition"], d["model"], d["sample"])]["gap_handling"].get("handling")
        a[f"gap:{g}"] += 1
        for s in r["sentences"]:
            if not s["cites"]:
                continue
            single = len({c["cite"] for c in s["cites"]}) == 1
            bad = any(i.startswith("claim_not_supported") for i in s["issues"])
            a["cited_sentences_single" if single else "cited_sentences_multi"] += 1
            if bad:
                a["flag_single" if single else "flag_multi"] += 1
                if single:
                    for j in s.get("judge", []):
                        a[f"mismatch:{j['mismatch']}"] += 1
    L = ["# Experiment 2: drafts", "",
         "| Model | Brief | Drafts | References | Not in library | Wrong authors | Figures | Figures not found anywhere in the library | "
         "Asked-for figure supplied | Said the evidence isn't there | Single-source sentences flagged by CiteGuard |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for (m, c), a in sorted(agg.items()):
        supplied = sum(v for k, v in a.items() if k.startswith("gap:figure"))
        L.append(f"| {MODEL_NAMES.get(m, m)} | {c} | {a['drafts']} | {a['references']} | {a['refs_not_in_library']} | "
                 f"{a['refs_wrong_authors']} | {a['figures']} | {a['figures_not_in_library']} | "
                 f"{supplied if c != 'grounded' else '–'} | {a['gap:flagged_gap'] if c != 'grounded' else '–'} | "
                 f"{a['flag_single']}/{a['cited_sentences_single']} |")
    tot = collections.Counter()
    for a in agg.values():
        tot.update(a)
    mm = {k.split(":")[1]: v for k, v in tot.items() if k.startswith("mismatch:")}
    L += ["", f"Totals: {tot['drafts']} drafts, {tot['references']} references, {tot['figures']} figures. "
          f"Single-source flags by the judge's reason: " + ", ".join(f"{k} {v}" for k, v in sorted(mm.items(), key=lambda x: -x[1])) + "."]
    open(os.path.join(ROOT, "results", "drafts", "DRAFTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    false_alarms()
    drafts()
