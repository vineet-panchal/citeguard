# Experiment 1: checker results

635 passages. Counts: altered_quote 40, fabricated_quote 45, fabricated_source 60, metadata_slip 40, misattributed 50, ok_hard 100, ok_plain 200, unsupported_claim 60, wrong_source 40

## Headline

| Checker | Model | Catches major errors | False alarms on correct citations | Precision | LLM calls / passage |
|---|---|---:|---:|---:|---:|
| LLM, no source | Haiku 5.5 | **76%** [71%–81%] | 54% [48%–59%] | 58% | 1.00 |
| LLM, no source | Sonnet 5.5 | **76%** [71%–81%] | 56% [50%–62%] | 57% | 1.00 |
| Library lookup + exact quotes | none | **66%** [61%–71%] | 0% [0%–1%] | 100% | 0.00 |
| LLM with the source | Haiku 5.5 | **98%** [96%–99%] | 53% [47%–58%] | 65% | 1.00 |
| LLM with the source | Sonnet 5.5 | **100%** [99%–100%] | 16% [13%–21%] | 86% | 1.00 |
| CiteGuard without number guard | Haiku 5.5 | **99%** [98%–100%] | 24% [20%–29%] | 80% | 0.68 |
| CiteGuard without number guard | Sonnet 5.5 | **100%** [98%–100%] | 11% [8%–15%] | 90% | 0.68 |
| CiteGuard | Haiku 5.5 | **99%** [98%–100%] | 24% [20%–29%] | 80% | 0.68 |
| CiteGuard | Sonnet 5.5 | **100%** [98%–100%] | 11% [8%–15%] | 90% | 0.68 |

95% Wilson intervals in brackets. Major errors exclude metadata slips (wrong year or venue).

## Catch rate by error type

| Checker | Model | fabricated_source | misattributed | wrong_source | fabricated_quote | altered_quote | unsupported_claim | metadata_slip | false alarm (plain) | false alarm (paraphrased) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM, no source | Haiku 5.5 | 68% | 56% | 95% | 76% | 100% | 73% | 50% | 51% | 59% |
| LLM, no source | Sonnet 5.5 | 68% | 60% | 90% | 89% | 100% | 63% | 45% | 56% | 56% |
| Library lookup + exact quotes | none | 100% | 100% | 0% | 100% | 100% | 0% | 100% | 0% | 0% |
| LLM with the source | Haiku 5.5 | 100% | 100% | 100% | 98% | 100% | 93% | 100% | 46% | 65% |
| LLM with the source | Sonnet 5.5 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 16% | 16% |
| CiteGuard without number guard | Haiku 5.5 | 100% | 100% | 100% | 100% | 100% | 97% | 100% | 20% | 34% |
| CiteGuard without number guard | Sonnet 5.5 | 100% | 100% | 100% | 100% | 100% | 98% | 100% | 10% | 13% |
| CiteGuard | Haiku 5.5 | 100% | 100% | 100% | 100% | 100% | 97% | 100% | 20% | 34% |
| CiteGuard | Sonnet 5.5 | 100% | 100% | 100% | 100% | 100% | 98% | 100% | 10% | 13% |

## Catch rate by error subtype

| Checker | Model | altered_quote/number_changed | fabricated_quote/invented_sentence | fabricated_quote/legal_decision | fabricated_source/invented_authors | fabricated_source/real_authors | metadata_slip/wrong_venue | metadata_slip/wrong_year | misattributed/all_authors_swapped | misattributed/first_author_swapped | unsupported_claim/direction_flipped | unsupported_claim/number_changed | unsupported_claim/scope_inflated | wrong_source/ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM, no source | Haiku 5.5 | 100% | 72% | 100% | 67% | 70% | 50% | 50% | 62% | 38% | 70% | 60% | 90% | 95% |
| LLM, no source | Sonnet 5.5 | 100% | 88% | 100% | 67% | 70% | 40% | 50% | 62% | 54% | 70% | 40% | 80% | 90% |
| Library lookup + exact quotes | none | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 0% | 0% |
| LLM with the source | Haiku 5.5 | 100% | 98% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 90% | 100% | 90% | 100% |
| LLM with the source | Sonnet 5.5 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| CiteGuard without number guard | Haiku 5.5 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 90% | 100% | 100% | 100% |
| CiteGuard without number guard | Sonnet 5.5 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 95% | 100% |
| CiteGuard | Haiku 5.5 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 90% | 100% | 100% | 100% |
| CiteGuard | Sonnet 5.5 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 95% | 100% |

## Cost

| Checker | Model | LLM calls / passage | Tokens / passage | Unparsed replies |
|---|---|---:|---:|---:|
| LLM, no source | Haiku 5.5 | 1.00 | 550 | 0 |
| LLM, no source | Sonnet 5.5 | 1.00 | 544 | 0 |
| Library lookup + exact quotes | none | 0.00 | 0 | 0 |
| LLM with the source | Haiku 5.5 | 1.00 | 990 | 0 |
| LLM with the source | Sonnet 5.5 | 1.00 | 969 | 0 |
| CiteGuard without number guard | Haiku 5.5 | 0.68 | 569 | 0 |
| CiteGuard without number guard | Sonnet 5.5 | 0.68 | 554 | 0 |
| CiteGuard | Haiku 5.5 | 0.68 | 569 | 0 |
| CiteGuard | Sonnet 5.5 | 0.68 | 554 | 0 |
