"""Bundle results into docs/data.json for the static results site (docs/index.html)."""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from citeguard.library import load_library, doc_reference  # noqa: E402
from citeguard.passages import load_passages  # noqa: E402
from citeguard.score import CHECKER_NAMES, MODEL_NAMES, load_runs  # noqa: E402


def main():
    main_dir = os.path.join(ROOT, "results", "main")
    summary = json.load(open(os.path.join(main_dir, "summary.json")))
    ps = load_passages(os.path.join(ROOT, "data", "passages.jsonl"))
    docs = {d.id: d for d in load_library(os.path.join(ROOT, "data", "library.json"))}
    runs = load_runs(os.path.join(main_dir, "runs.jsonl"))
    verdicts = {}
    for r in runs:
        verdicts.setdefault(r["pid"], {})[f"{r['checker']}|{r['model']}"] = {
            "v": r["verdict"], "why": (r.get("reason") or "")[:300], "sug": (r.get("suggestion") or {}).get("doc")}
    passages = []
    for p in ps:
        src = docs.get(p.cited_doc) if p.cited_doc else None
        passages.append({"id": p.id, "text": p.text, "ref": p.reference, "label": p.label, "type": p.error_type,
                         "sub": p.subtype, "hard": p.hard, "cited": p.cited_doc, "source": p.source_doc,
                         "src_text": src.sentences if src else None, "verdicts": verdicts.get(p.id, {})})
    drafts = None
    dpath = os.path.join(ROOT, "results", "drafts")
    if os.path.exists(os.path.join(dpath, "summary.json")):
        drafts = json.load(open(os.path.join(dpath, "summary.json")))
        reviews = [json.loads(l) for l in open(os.path.join(dpath, "reviews.jsonl"))]
        texts = {(d["topic"], d["condition"], d["model"], d["sample"]): d["draft"]
                 for d in map(json.loads, open(os.path.join(dpath, "drafts.jsonl")))}
        drafts["items"] = [{"topic": r["topic"], "condition": r["condition"], "model": r["model"], "sample": r["sample"],
                            "draft": texts.get((r["topic"], r["condition"], r["model"], r["sample"]), ""),
                            "gap": r["gap_handling"], "sentences": r["review"]["sentences"],
                            "references": r["review"]["references"]} for r in reviews]
    out = {"summary": summary, "passages": passages, "drafts": drafts, "checker_names": CHECKER_NAMES,
           "model_names": MODEL_NAMES}
    json.dump(out, open(os.path.join(ROOT, "docs", "data.json"), "w"))
    print("wrote docs/data.json", os.path.getsize(os.path.join(ROOT, "docs", "data.json")) // 1024, "KB")


if __name__ == "__main__":
    main()
