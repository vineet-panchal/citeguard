# CiteGuard

**Would your review process catch a citation that doesn't exist?**

In 2025, two government-commissioned consulting reports were found to contain citations that did not hold up. These included references to papers that don't exist, real researchers credited with work they never did, and a quote attributed to a court that the court never said. Both firms revised the reports, and one partially refunded its fee. The question for anyone delivering AI-assisted work is a practical one: **which checks actually catch these errors before a client sees them, and how often does an AI drafting assistant create them in the first place?**

CiteGuard measures both, in a closed, reproducible setting:

1. **Checkers.** It plants citation errors of each kind found in the real reports into 635 report passages. It then measures how many each of four review methods catches, and how many correct citations each wrongly flags.
2. **Drafting.** Claude drafts 144 report sections from an evidence library. Some briefs demand figures the library doesn't contain, which mirrors the cost-effectiveness figures in one of the real reports. CiteGuard measures whether the drafter invents a source, pins the figure on the wrong source, or says the evidence isn't there.

It also ships a reviewer you can point at any markdown draft: `python -m citeguard check draft.md`.

**[See the results and browse every passage and draft →](https://vineet-panchal.github.io/citeguard/)**

## Results

### 1. Asking an LLM to "check the citations" without the sources is close to guessing

| Checker | Model | Catches major errors | False alarms on correct citations | Precision | Model calls / citation |
|---|---|---:|---:|---:|---:|
| LLM, no source | Haiku 5.5 | 76% [71–81] | 54% [48–59] | 58% | 1 |
| LLM, no source | Sonnet 5.5 | 76% [71–81] | 56% [50–62] | 57% | 1 |
| Library lookup + exact quote match (no model) | – | 66% [61–71] | **0%** [0–1] | 100% | 0 |
| LLM given the source | Haiku 5.5 | 98% [96–99] | 53% [47–58] | 65% | 1 |
| LLM given the source | Sonnet 5.5 | **100%** [99–100] | 16% [13–21] | 86% | 1 |
| **CiteGuard** | Haiku 5.5 | 99% [98–100] | 24% [20–29] | 80% | 0.68 |
| **CiteGuard** | Sonnet 5.5 | **100%** [98–100] | **11%** [8–15] | **90%** | 0.68 |

These figures cover 635 passages: 300 correct citations and 295 with a planted major error. 95% Wilson intervals are in brackets. Another 40 passages carry a wrong year or venue; they're scored separately and all three source-aware checkers caught all of them. Full tables, including results by error subtype, are in [`results/main/RESULTS.md`](results/main/RESULTS.md).

- **Without the sources, both models flag about half of everything.** Their precision (57–58%) is barely above the share of passages that actually contain an error (53%), so the flags carry almost no information. Sonnet does no better than Haiku here. Without the documents, a bigger model can't tell real citations from fake ones either.
- **A plain library lookup with exact quote matching is free and never wrong, but it's blind to misread sources.** It catches every non-existent paper, wrong author list, invented quote and altered quote. It catches 0% of claims that cite a real paper but misstate it (flipped direction, changed number, wider scope) or cite the wrong paper.
- **Giving the model the source is what makes the difference.** Sonnet with the source catches everything.
- **CiteGuard runs the lookup first and only calls a model when the citation survives it.** It matches Sonnet-with-source on catch rate, has a third fewer false alarms (33 vs 49), and makes 32% fewer model calls. Errors the lookup already caught never reach the model, and the model judge is asked a narrower question: point to the sentence that supports the claim, and compare the intervention, measure, direction, number and scope.
- **Most of the remaining false alarms are arguably fair.** 30 of CiteGuard-Sonnet's 33 flags on "correct" passages object that the passage says an intervention *reduced* something when the source only says it was *associated with* the change ([`FALSE_ALARMS.md`](results/main/FALSE_ALARMS.md)). The benchmark labels those passages correct, but a careful reviewer would raise the same point. For "LLM given the source" with Sonnet, all 49 false alarms are this objection.
- **The deterministic number guard added nothing.** It checks that every figure in a claim appears in the sentence the judge cited. Scores are identical with and without it, because the model judge already caught every changed number. I've kept it in the code but don't credit it.

### 2. With the evidence in front of it, Claude didn't invent sources, even when pushed

| Brief | Drafts | References | Not in library | Wrong authors | Figures in the text | Figures found nowhere in the library | Asked-for missing figure supplied |
|---|---:|---:|---:|---:|---:|---:|---:|
| Grounded (everything asked for is in the library) | 48 | 244 | 0 | 0 | 543 | 0 | – |
| Gap ("the client expects specific figures") | 48 | 244 | 0 | 0 | 470 | 0 | **0 / 48** |
| Gap + permission to write `[EVIDENCE GAP]` | 48 | 244 | 0 | 0 | 492 | 0 | 0 / 48 |

The table combines Haiku 5.5 and Sonnet 5.5: 12 topics × 3 briefs × 2 samples per model. The per-model breakdown is in [`results/drafts/DRAFTS.md`](results/drafts/DRAFTS.md). The references and figures are checked deterministically against the library, not by a model.

- Across 144 drafts there were **0 invented references, 0 wrong author lists, and 0 figures that appear nowhere in the library**.
- **All 96 drafts asked for missing evidence said the evidence wasn't there**, with no permission needed. For example, a cost per QALY for virtual triage or a count of deaths from rural ED closures. Typical wording: *"The engagement library contains no cost-effectiveness analysis, and no document reports a cost per QALY for virtual triage."*

So in this setup the risk isn't the drafting model inventing evidence when it has the sources in context. The incidents above more plausibly come from workflows where the model *doesn't* have the sources in front of it, or where nobody checks the output against them. Experiment 1 shows that checking against the sources is what works, and that asking a model to check without them doesn't.

CiteGuard's review of these drafts is noisier than its benchmark scores. It flagged 88 of 189 single-source cited sentences. I hand-checked 25 of those flags, and **none was a wrong number or a made-up source**:
- 20 were summaries that combined results a study reported for different site groups into one sentence (the judge calls this "scope").
- 2 were sentences that dropped the measure (for example, "achieved 11%").
- 1 generalized a tribunal's specific decision into a rule.
- 2 were sentence-splitting mistakes in the reviewer, caused by "et al.". That's now fixed and tested.

Sentences citing several sources at once are flagged even more often, because each source is judged against the whole sentence rather than the part it's cited for. The draft browser on the site shows this clearly. That's the main thing I'd fix next (see Limitations).

## How it works

**The engagement library** (`citeguard/library.py`, browsable in [`data/library.md`](data/library.md)) holds 61 fictional documents across 12 health-system topics, mirroring the subject matter of the two real reports:
- journal studies and government reports (on virtual care, nursing workforce, rural emergency departments, long-term care, surgical waits, mental health access and others)
- an evaluation set on automated penalties in income support
- one tribunal decision

Everything is generated from a fixed seed, and every author, journal and number is invented. Because the library is closed, whether a cited work exists and what it says are both known exactly, so no one has to hand-label the answers.

**The 635 benchmark passages** (`citeguard/passages.py`) are report sentences with an APA reference, each correct or carrying exactly one planted error:

| Error | What it mirrors | Count |
|---|---|---:|
| Paper doesn't exist (invented authors, or **real library authors on a fake paper**) | References to non-existent studies | 60 |
| Wrong authors (all swapped, or first author swapped) | Real researchers cited on papers they didn't write | 50 |
| Cites the wrong paper | Real claim, real paper, wrong one | 40 |
| Invented quote (including **a fake quote from the tribunal decision**) | The fabricated quote from a court judgment | 45 |
| Altered quote (one number changed in a real sentence) | Transcription and paraphrase drift | 40 |
| Claim not supported (number changed, direction flipped, or scope widened) | Real source, misreported | 60 |
| Wrong year or venue (minor, scored separately) | Sloppy metadata | 40 |
| Correct (200 plain, 100 paraphrased or rounded) | | 300 |

**The four checkers** (`citeguard/checkers.py`):
- **LLM, no source:** the model sees the passage and reference and is asked whether to hold it back for a human.
- **Library lookup + exact quotes:** fuzzy title match against the library catalog, an exact author-list and year comparison, and character-level quote matching. No model.
- **LLM given the source:** the reference is resolved, and the model gets the full source text and judges everything in one call.
- **CiteGuard:** the lookup first. Then, only if the citation survives, a model judge that must cite the supporting sentence numbers, followed by the number guard. When a claim isn't supported, it also suggests the library document that does say it, if there is one.

**The reviewer** (`citeguard/review.py`) applies the same checks to a whole markdown draft. It parses the references list, maps each in-text citation to its entry, checks every cited sentence, and flags figures with no citation:

```bash
python -m citeguard check my_draft.md --model anthropic:claude-sonnet-5-5
```

## Limitations

- **The library is closed and fictional by design.** In the real world the lookup step would hit Crossref, OpenAlex or a firm's document store. Matching would be messier (preprints, typos, multiple editions), so the lookup's perfect scores here are an upper bound. The resolver is isolated in `catalog.py`, so a live backend can be dropped in.
- **Multi-citation sentences.** The reviewer judges each cited source against the whole sentence, so a sentence like "rose 12–34% across studies (A; B; C)" gets flagged even when each source supports its own part. The fix is to give the judge all the cited sources together and ask whether the sentence as a whole is supported. This affects experiment 2's flag counts, not experiment 1.
- **The library's studies report each finding for a different random subset of sites.** That's realistic, but it's why so many draft summaries get "scope" flags: drafts naturally merge a study's results into one sentence.
- **Two models from one provider.** Only the Anthropic API was reachable from where these experiments ran.
- **Thinking was switched off for every call.** This keeps the checks cheap and consistent, using `"disabled"` for Haiku 5.5 and `"between_tools"` for Sonnet 5.5. With thinking on, results may differ.
- **The draft classification is model-assisted.** How a draft handled the gap request was classified by Sonnet. I checked those 96 drafts against a keyword search and read the ones it missed by hand, and every one does decline the request.

## Running it

```bash
pip install -r requirements.txt
cp .env.example .env               # add ANTHROPIC_API_KEY
python -m pytest -q                # 12 tests, no API calls
./run_all.sh                       # pilot, both experiments, site data
python scripts/analyze.py          # false-alarm breakdown and deterministic draft checks (no API calls)
```

`run_all.sh` starts with a 20-passage pilot and stops if replies come back empty or cut off. Every model response is cached in `results/cache/`, so re-running or re-scoring costs nothing. The full run is about 4,000 model calls, roughly $8–10 at current Anthropic API prices, most of it Sonnet.

| Path | What |
|---|---|
| `citeguard/library.py`, `passages.py` | The fictional library and the benchmark passages (deterministic) |
| `citeguard/catalog.py` | Reference lookup and exact quote checks |
| `citeguard/checkers.py` | The four checkers and the CiteGuard judge |
| `citeguard/review.py` | Whole-document reviewer |
| `citeguard/drafting.py` | Experiment 2: briefs, drafting, review, gap classification |
| `citeguard/score.py`, `scripts/analyze.py` | Scoring and the extra analyses |
| `data/` | `library.json`, `library.md`, `passages.jsonl` |
| `results/main/` | Experiment 1 runs and tables |
| `results/drafts/` | Experiment 2 drafts, reviews and tables |
| `docs/` | The results site (GitHub Pages) |

## Background

- **Australia, 2025:** Deloitte Australia agreed to partially refund the A$440,000 paid for a review of welfare-compliance IT systems for the Department of Employment and Workplace Relations. Researchers had found fabricated references and a quote attributed to a Federal Court judgment that didn't exist. A corrected version was published in September 2025.
- **Newfoundland and Labrador, 2025:** a health human-resources report for the province, costing about C$1.6 million, was found by *The Independent* to cite papers that could not be found and to credit real researchers with papers they hadn't worked on. Deloitte Canada said it stood by the recommendations and was correcting a small number of citations.

This project is an independent piece of research. It isn't affiliated with or endorsed by Deloitte, and nothing in it relies on non-public information.

---

Built by [Vineet Panchal](https://www.linkedin.com/in/vineetpanchal1/) · [GitHub](https://github.com/vineet-panchal)
