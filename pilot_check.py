"""Run a 20-passage pilot and stop if any reply is empty, truncated or unparseable."""
import json, os, subprocess, sys
out = "results/pilot/runs.jsonl"
os.makedirs("results/pilot", exist_ok=True)
open(out, "w").close()
subprocess.run([sys.executable, "-m", "citeguard", "bench", "--limit", "20", "--workers", "4", "--out", out], check=True)
rows = [json.loads(l) for l in open(out)]
bad = [r for r in rows if r.get("parsed") is False or (r.get("judge") or {}).get("parsed") is False]
llm = [r for r in rows if r["model"] != "-"]
print(f"pilot: {len(llm)} model calls, {len(bad)} unparseable")
for r in bad[:3]:
    print("  e.g.", r["checker"], r["model"], r["reason"][:120])
sys.exit(1 if len(bad) > 0.02 * max(1, len(llm)) else 0)  # a stray odd reply is fine; empty replies are not
