"""Experiment 1: run every checker over every benchmark passage."""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor

from .catalog import Catalog
from .checkers import CHECKERS, LLM_CHECKERS
from .library import load_library
from .passages import load_passages


def run_bench(data_dir: str, out_path: str, models: list[str], checkers: list[str], workers: int = 8,
              limit: int | None = None) -> None:
    docs = load_library(os.path.join(data_dir, "library.json"))
    ps = load_passages(os.path.join(data_dir, "passages.jsonl"))
    if limit:
        ps = ps[:limit]
    cat = Catalog(docs)
    done = set()
    if os.path.exists(out_path):
        for l in open(out_path):
            r = json.loads(l)
            done.add((r["pid"], r["checker"], r["model"]))
    jobs = []
    for c in checkers:
        for m in (models if c in LLM_CHECKERS else ["-"]):
            for p in ps:
                if (p.id, c, m) not in done:
                    jobs.append((c, m, p))
    print(f"{len(jobs)} checks to run ({len(done)} already done)")

    def work(job):
        c, m, p = job
        r = CHECKERS[c](p.text, p.reference, cat, m if m != "-" else None)
        r.pop("quotes", None)
        return {"pid": p.id, "checker": c, "model": m, **r}

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "a") as fh, ThreadPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(work, jobs)):
            fh.write(json.dumps(r, default=str) + "\n")
            if (k + 1) % 200 == 0:
                fh.flush()
                print(f"  {k + 1}/{len(jobs)}")
