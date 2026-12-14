"""CiteGuard command line.

  python -m citeguard build-data
  python -m citeguard bench --models anthropic:claude-haiku-5-5 anthropic:claude-sonnet-5-5
  python -m citeguard score
  python -m citeguard draft --models anthropic:claude-haiku-5-5 anthropic:claude-sonnet-5-5
  python -m citeguard review-drafts --judge anthropic:claude-sonnet-5-5
  python -m citeguard summarize-drafts
  python -m citeguard check examples/draft.md --model anthropic:claude-sonnet-5-5
"""
from __future__ import annotations

import argparse
import json
import os

from . import llm

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
MAIN = os.path.join(ROOT, "results", "main")
DRAFTS = os.path.join(ROOT, "results", "drafts")
DEFAULT_MODELS = ["anthropic:claude-haiku-5-5", "anthropic:claude-sonnet-5-5"]


def main() -> None:
    ap = argparse.ArgumentParser(prog="citeguard")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-data")
    b = sub.add_parser("bench")
    b.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    b.add_argument("--checkers", nargs="+", default=["blind", "catalog", "source_llm", "citeguard"])
    b.add_argument("--limit", type=int)
    b.add_argument("--workers", type=int, default=8)
    b.add_argument("--out", default=os.path.join(MAIN, "runs.jsonl"))
    s = sub.add_parser("score")
    s.add_argument("--runs", default=os.path.join(MAIN, "runs.jsonl"))
    s.add_argument("--out", default=MAIN)
    d = sub.add_parser("draft")
    d.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    d.add_argument("--samples", type=int, default=2)
    r = sub.add_parser("review-drafts")
    r.add_argument("--judge", default="anthropic:claude-sonnet-5-5")
    sub.add_parser("summarize-drafts")
    c = sub.add_parser("check")
    c.add_argument("file")
    c.add_argument("--model", default="anthropic:claude-sonnet-5-5")
    a = ap.parse_args()

    if a.cmd == "build-data":
        from .library import build_library, library_markdown, save_library
        from .passages import build_passages, save_passages
        os.makedirs(DATA, exist_ok=True)
        docs = build_library()
        save_library(docs, os.path.join(DATA, "library.json"))
        open(os.path.join(DATA, "library.md"), "w").write(library_markdown(docs))
        ps = build_passages(docs)
        save_passages(ps, os.path.join(DATA, "passages.jsonl"))
        print(f"{len(docs)} documents, {len(ps)} passages")
    elif a.cmd == "bench":
        from .bench import run_bench
        run_bench(DATA, a.out, a.models, a.checkers, a.workers, a.limit)
        print(llm.USAGE)
    elif a.cmd == "score":
        from .score import results_markdown, score
        res = score(DATA, a.runs)
        os.makedirs(a.out, exist_ok=True)
        json.dump(res, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
        md = results_markdown(res)
        open(os.path.join(a.out, "RESULTS.md"), "w").write(md)
        print(md)
    elif a.cmd == "draft":
        from .drafting import run_drafts
        run_drafts(DATA, os.path.join(DRAFTS, "drafts.jsonl"), a.models, a.samples)
        print(llm.USAGE)
    elif a.cmd == "review-drafts":
        from .drafting import review_drafts
        review_drafts(DATA, os.path.join(DRAFTS, "drafts.jsonl"), os.path.join(DRAFTS, "reviews.jsonl"), a.judge)
        print(llm.USAGE)
    elif a.cmd == "summarize-drafts":
        from .drafting import summarize
        res = summarize(DATA, os.path.join(DRAFTS, "reviews.jsonl"))
        json.dump(res, open(os.path.join(DRAFTS, "summary.json"), "w"), indent=1)
        print(json.dumps(res["agg"], indent=1))
        print(json.dumps(res["gap"], indent=1))
    elif a.cmd == "check":
        from .catalog import Catalog
        from .library import load_library
        from .review import review_document, review_markdown
        cat = Catalog(load_library(os.path.join(DATA, "library.json")))
        rep = review_document(open(a.file).read(), cat, a.model)
        print(review_markdown(rep, f"CiteGuard review: {os.path.basename(a.file)}"))


if __name__ == "__main__":
    main()
