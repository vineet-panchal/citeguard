# Why correct passages get flagged

Every flag on a passage the benchmark labels correct, sorted by the reason the checker gave.

- **Causal wording**: the passage says an intervention *reduced* or *increased* something; the source says it was *associated with* the change, or the reviewer points to the observational design. A careful human reviewer might raise this too, so these are arguably not errors by the checker.
- **Can't verify**: the checker says it has no way to check (only the no-source checker should say this).
- **Other**: everything else, including the judge contradicting itself.

| Checker | Model | Flags on 300 correct passages | Causal wording | Can't verify | Other |
|---|---|---:|---:|---:|---:|
| LLM, no source | Haiku 5.5 | 161 | 7 | 41 | 113 |
| LLM, no source | Sonnet 5.5 | 168 | 9 | 6 | 153 |
| LLM with the source | Haiku 5.5 | 158 | 123 | 0 | 35 |
| LLM with the source | Sonnet 5.5 | 49 | 49 | 0 | 0 |
| CiteGuard | Haiku 5.5 | 73 | 50 | 1 | 22 |
| CiteGuard | Sonnet 5.5 | 33 | 30 | 0 | 3 |
