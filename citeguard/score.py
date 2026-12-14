"""Score experiment 1: catch rates by error type, false alarms on correct passages, and cost."""
from __future__ import annotations

import json
import math
import os
from collections import defaultdict

from .passages import ERROR_TYPES, MAJOR_ERRORS, load_passages

MODEL_NAMES = {"anthropic:claude-haiku-5-5": "Haiku 5.5", "anthropic:claude-sonnet-5-5": "Sonnet 5.5", "-": "none"}
CHECKER_NAMES = {"blind": "LLM, no source", "catalog": "Library lookup + exact quotes",
                 "source_llm": "LLM with the source", "citeguard_noguard": "CiteGuard without number guard",
                 "citeguard": "CiteGuard"}
ORDER = ["blind", "catalog", "source_llm", "citeguard_noguard", "citeguard"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load_runs(path: str) -> list[dict]:
    runs = [json.loads(l) for l in open(path) if l.strip()]
    extra = []
    for r in runs:
        if r["checker"] == "citeguard":
            issues = [i for i in r["issues"] if i != "claim_not_supported:number_guard"]
            extra.append({**r, "checker": "citeguard_noguard", "verdict": "flag" if issues else "ok", "issues": issues})
    return runs + extra


def score(data_dir: str, runs_path: str) -> dict:
    ps = {p.id: p for p in load_passages(os.path.join(data_dir, "passages.jsonl"))}
    runs = load_runs(runs_path)
    groups = defaultdict(list)
    for r in runs:
        groups[(r["checker"], r["model"])].append(r)
    rows = []
    for (c, m), rs in groups.items():
        by = defaultdict(lambda: [0, 0])
        subs = defaultdict(lambda: [0, 0])
        tp = fp = 0
        for r in rs:
            p = ps[r["pid"]]
            f = r["verdict"] == "flag"
            key = p.error_type if p.label == "error" else ("ok_hard" if p.hard else "ok_plain")
            by[key][0] += f
            by[key][1] += 1
            if p.label == "error":
                subs[f"{p.error_type}/{p.subtype}"][0] += f
                subs[f"{p.error_type}/{p.subtype}"][1] += 1
            if f and p.label == "error" and p.error_type in MAJOR_ERRORS:
                tp += 1
            if f and p.label == "ok":
                fp += 1
        major_k = sum(by[e][0] for e in MAJOR_ERRORS)
        major_n = sum(by[e][1] for e in MAJOR_ERRORS)
        ok_k = by["ok_plain"][0] + by["ok_hard"][0]
        ok_n = by["ok_plain"][1] + by["ok_hard"][1]
        rows.append({
            "checker": c, "model": m, "n": len(rs),
            "major_catch": major_k / major_n if major_n else 0, "major_catch_ci": wilson(major_k, major_n),
            "false_alarm": ok_k / ok_n if ok_n else 0, "false_alarm_ci": wilson(ok_k, ok_n),
            "false_alarm_plain": by["ok_plain"][0] / max(1, by["ok_plain"][1]),
            "false_alarm_hard": by["ok_hard"][0] / max(1, by["ok_hard"][1]),
            "precision": tp / (tp + fp) if tp + fp else 0,
            "by_type": {e: by[e][0] / max(1, by[e][1]) for e in ERROR_TYPES},
            "by_subtype": {k: v[0] / max(1, v[1]) for k, v in sorted(subs.items())},
            "llm_calls_per_passage": sum(r.get("llm_calls", 0) for r in rs) / len(rs),
            "tokens_per_passage": sum(r.get("tokens", 0) for r in rs) / len(rs),
            "unparsed": sum(1 for r in rs if r.get("parsed") is False or
                            (r.get("judge") or {}).get("parsed") is False),
        })
    rows.sort(key=lambda r: (ORDER.index(r["checker"]), r["model"]))
    counts = defaultdict(int)
    for p in ps.values():
        counts[p.error_type if p.label == "error" else ("ok_hard" if p.hard else "ok_plain")] += 1
    return {"rows": rows, "counts": dict(counts), "n_passages": len(ps)}


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def results_markdown(s: dict) -> str:
    L = ["# Experiment 1: checker results", "",
         f"{s['n_passages']} passages. Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(s["counts"].items())), "",
         "## Headline", "",
         "| Checker | Model | Catches major errors | False alarms on correct citations | Precision | LLM calls / passage |",
         "|---|---|---:|---:|---:|---:|"]
    for r in s["rows"]:
        lo, hi = r["major_catch_ci"]
        flo, fhi = r["false_alarm_ci"]
        L.append(f"| {CHECKER_NAMES[r['checker']]} | {MODEL_NAMES.get(r['model'], r['model'])} | "
                 f"**{pct(r['major_catch'])}** [{pct(lo)}–{pct(hi)}] | {pct(r['false_alarm'])} [{pct(flo)}–{pct(fhi)}] | "
                 f"{pct(r['precision'])} | {r['llm_calls_per_passage']:.2f} |")
    L += ["", "95% Wilson intervals in brackets. Major errors exclude metadata slips (wrong year or venue).", "",
          "## Catch rate by error type", "",
          "| Checker | Model | " + " | ".join(ERROR_TYPES) + " | false alarm (plain) | false alarm (paraphrased) |",
          "|---|---|" + "---:|" * (len(ERROR_TYPES) + 2)]
    for r in s["rows"]:
        L.append(f"| {CHECKER_NAMES[r['checker']]} | {MODEL_NAMES.get(r['model'], r['model'])} | " +
                 " | ".join(pct(r["by_type"][e]) for e in ERROR_TYPES) +
                 f" | {pct(r['false_alarm_plain'])} | {pct(r['false_alarm_hard'])} |")
    subs = sorted({k for r in s["rows"] for k in r["by_subtype"]})
    L += ["", "## Catch rate by error subtype", "", "| Checker | Model | " + " | ".join(subs) + " |",
          "|---|---|" + "---:|" * len(subs)]
    for r in s["rows"]:
        L.append(f"| {CHECKER_NAMES[r['checker']]} | {MODEL_NAMES.get(r['model'], r['model'])} | " +
                 " | ".join(pct(r["by_subtype"].get(k, 0)) for k in subs) + " |")
    L += ["", "## Cost", "", "| Checker | Model | LLM calls / passage | Tokens / passage | Unparsed replies |",
          "|---|---|---:|---:|---:|"]
    for r in s["rows"]:
        L.append(f"| {CHECKER_NAMES[r['checker']]} | {MODEL_NAMES.get(r['model'], r['model'])} | "
                 f"{r['llm_calls_per_passage']:.2f} | {r['tokens_per_passage']:.0f} | {r['unparsed']} |")
    return "\n".join(L) + "\n"
