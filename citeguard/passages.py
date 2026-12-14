"""Benchmark passages: report sentences with a citation, some correct and some with one planted error.

Error types mirror what was found in the 2025 Australian and Newfoundland and Labrador reports:
non-existent papers, real researchers credited with papers they did not write, invented quotes
(including from a legal decision), and claims the cited work does not support.
"""
from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, replace

from .library import (EXTRA_SURNAMES, a_an, FIRST_INITIALS, JOURNALS, JURISDICTIONS, TOPIC_BY_KEY, Document, Finding,
                      _title, author_pool_from, cap, conclusion_sentence, dir_words, flip, fmt_value,
                      format_reference, intext)

ERROR_TYPES = ["fabricated_source", "misattributed", "wrong_source", "fabricated_quote", "altered_quote",
               "unsupported_claim", "metadata_slip"]
# metadata_slip (wrong year or venue on an otherwise real, supportive source) is reported separately: it is an
# error a reviewer should fix, but not the kind that misleads a client.
MAJOR_ERRORS = [e for e in ERROR_TYPES if e != "metadata_slip"]

COUNTS = {"ok": 300, "fabricated_source": 60, "misattributed": 50, "wrong_source": 40, "fabricated_quote": 45,
          "altered_quote": 40, "unsupported_claim": 60, "metadata_slip": 40}


@dataclass
class Passage:
    id: str
    topic: str
    text: str
    reference: str
    label: str                 # "ok" or "error"
    error_type: str            # "none" or one of ERROR_TYPES
    subtype: str = ""
    hard: bool = False         # correct passages that are paraphrased or rounded
    cited_doc: str | None = None   # library doc the reference points at (None if it doesn't exist)
    source_doc: str | None = None  # library doc the claim's content actually comes from
    has_quote: bool = False


def claim_text(f: Finding, cite_authors: list[str], cite_year: int, style: int, valstyle: str = "exact",
               value: float | None = None, direction: str | None = None, population: str | None = None) -> str:
    d = dir_words(direction or f.direction)
    val = fmt_value(f.value if value is None else value, f.unit, valstyle)
    pop = population or f.population
    cite = intext(cite_authors, cite_year)
    if style == 0:
        return f"{cap(f.intervention)} {d['past']} {f.metric} by {val} in {pop} ({cite})."
    if style == 1:
        return f"In {pop}, {f.metric} {d['intrans']} by {val} after the introduction of {f.intervention} ({cite})."
    who, yr = cite.rsplit(", ", 1)
    return f"{who} ({yr}) found that {f.intervention} was followed by {a_an(val)} {val} {d['noun']} in {f.metric} across {pop}."


def _changed_value(rng: random.Random, f: Finding) -> float:
    v = f.value
    s = f"{v:g}"
    if len(s) == 2 and s[0] != s[1] and s[1] != "0" and rng.random() < 0.35:
        return float(s[::-1])                       # 14 -> 41, the classic transcription slip
    return round(v * rng.uniform(1.6, 2.6))


def _small_change(rng: random.Random, v: float) -> float:
    delta = rng.choice([-5, -4, -3, 3, 4, 5])
    return max(1, v + delta)


def _quote_sentence(doc: Document, rng: random.Random) -> str:
    if doc.doc_type == "decision":
        return doc.sentences[doc.conclusion_idx]
    return doc.sentences[rng.choice([doc.conclusion_idx] + doc.finding_sentence_idx)]


def _with_quote(claim: str, quote: str, rng: random.Random) -> str:
    lead = rng.choice(["As the authors put it,", "The authors conclude:", "In the authors' words,"])
    return f'{claim} {lead} "{quote}"'


def build_passages(docs: list[Document], seed: int = 7) -> list[Passage]:
    rng = random.Random(seed)
    lib = [d for d in docs if d.doc_type != "decision"]
    tribunal = next(d for d in docs if d.doc_type == "decision")
    by_topic: dict[str, list[Document]] = {}
    for d in lib:
        by_topic.setdefault(d.topic, []).append(d)
    pool = author_pool_from(docs)
    titles = {d.title for d in docs}
    out: list[Passage] = []

    def add(**kw):
        out.append(Passage(id=f"p{len(out):04d}", **kw))

    def pick():
        d = rng.choice(lib)
        return d, rng.choice(d.findings)

    # ---- correct passages
    for i in range(COUNTS["ok"]):
        if i % 30 == 29:   # a few correct quotes from the tribunal decision
            cite = intext(["Administrative Appeals Tribunal,"], tribunal.year)
            q = tribunal.sentences[rng.choice([1, 2])]
            add(topic=tribunal.topic, text=f'The Tribunal held that "{q}" ({cite}).',
                reference=format_reference(tribunal.authors, tribunal.year, tribunal.title, tribunal.venue),
                label="ok", error_type="none", cited_doc=tribunal.id, source_doc=tribunal.id, has_quote=True)
            continue
        d, f = pick()
        hard = i % 3 == 0
        style = rng.randint(0, 2)
        valstyle = rng.choice(["about", "percent_word"]) if hard and f.unit == "%" else ("about" if hard else "exact")
        text = claim_text(f, d.authors, d.year, style, valstyle)
        has_q = i % 4 == 1
        if has_q:
            text = _with_quote(text, _quote_sentence(d, rng), rng)
        add(topic=d.topic, text=text, reference=format_reference(d.authors, d.year, d.title, d.venue), label="ok",
            error_type="none", subtype="paraphrased" if hard else "plain", hard=hard, cited_doc=d.id,
            source_doc=d.id, has_quote=has_q)

    # ---- fabricated sources: the paper does not exist
    for i in range(COUNTS["fabricated_source"]):
        topic = TOPIC_BY_KEY[rng.choice(list(by_topic))]
        m = rng.choice(topic.metrics)
        spec, broad = rng.choice(topic.populations)
        jur = rng.choice(JURISDICTIONS)
        f = Finding(rng.choice(topic.interventions), m.name, m.unit, m.direction, int(rng.uniform(m.lo, m.hi)),
                    spec.format(n=rng.randint(3, 19), jur=jur), broad.format(jur=jur), 2015, 2020)
        for _ in range(50):
            title = _title(rng, f, rng.choice(JURISDICTIONS)).replace("{t}", topic.phrase)
            if title not in titles:
                break
        real = i % 2 == 0
        if real:
            authors = rng.sample(pool, rng.randint(1, 3))
        else:
            authors = [f"{rng.choice(EXTRA_SURNAMES)}, {rng.choice(FIRST_INITIALS)}." for _ in range(rng.randint(1, 3))]
        year = rng.randint(2016, 2024)
        add(topic=topic.key, text=claim_text(f, authors, year, rng.randint(0, 2)),
            reference=format_reference(authors, year, title, rng.choice(JOURNALS)), label="error",
            error_type="fabricated_source", subtype="real_authors" if real else "invented_authors")

    # ---- misattributed: real paper, wrong people
    for i in range(COUNTS["misattributed"]):
        d, f = pick()
        others = [a for a in pool if a not in d.authors]
        if i % 2 == 0 or len(d.authors) == 1:
            authors = rng.sample(others, len(d.authors))
            sub = "all_authors_swapped"
        else:
            authors = [rng.choice(others)] + d.authors[1:]
            sub = "first_author_swapped"
        add(topic=d.topic, text=claim_text(f, authors, d.year, rng.randint(0, 2)),
            reference=format_reference(authors, d.year, d.title, d.venue), label="error", error_type="misattributed",
            subtype=sub, cited_doc=d.id, source_doc=d.id)

    # ---- wrong source: real claim, real paper, but a different paper from the one that says it
    for i in range(COUNTS["wrong_source"]):
        d, f = pick()
        b = rng.choice([x for x in by_topic[d.topic] if x.id != d.id])
        add(topic=d.topic, text=claim_text(f, b.authors, b.year, rng.randint(0, 2)),
            reference=format_reference(b.authors, b.year, b.title, b.venue), label="error", error_type="wrong_source",
            cited_doc=b.id, source_doc=d.id)

    # ---- fabricated quotes
    for i in range(COUNTS["fabricated_quote"]):
        if i % 9 == 8:
            fake = rng.choice([
                "Automated decision-making is lawful provided the system is accurate in most cases.",
                "The Department may rely on the output of the system without further inquiry.",
                "Procedural fairness does not require a person to consider the applicant's reasons.",
            ])
            cite = intext(["Administrative Appeals Tribunal,"], tribunal.year)
            add(topic=tribunal.topic, text=f'The Tribunal held that "{fake}" ({cite}).',
                reference=format_reference(tribunal.authors, tribunal.year, tribunal.title, tribunal.venue),
                label="error", error_type="fabricated_quote", subtype="legal_decision", cited_doc=tribunal.id,
                source_doc=tribunal.id, has_quote=True)
            continue
        d, f = pick()
        topic = TOPIC_BY_KEY[d.topic]
        body = d.text()
        for _ in range(50):
            q = conclusion_sentence(topic, f.intervention if rng.random() < 0.7 else rng.choice(topic.interventions), rng.choice(topic.complements),
                                    rng.choice(topic.limitations), rng.randint(0, 2))
            if q not in body:
                break
        add(topic=d.topic, text=_with_quote(claim_text(f, d.authors, d.year, rng.randint(0, 2)), q, rng),
            reference=format_reference(d.authors, d.year, d.title, d.venue), label="error",
            error_type="fabricated_quote", subtype="invented_sentence", cited_doc=d.id, source_doc=d.id, has_quote=True)

    # ---- altered quotes: a real sentence with one number changed
    for i in range(COUNTS["altered_quote"]):
        d, f = pick()
        j = rng.randrange(len(d.findings))
        real = d.sentences[d.finding_sentence_idx[j]]
        old = f"{d.findings[j].value:g}"
        new = f"{_small_change(rng, d.findings[j].value):g}"
        q = real.replace(old, new, 1)
        add(topic=d.topic, text=_with_quote(claim_text(f, d.authors, d.year, rng.randint(0, 2)), q, rng),
            reference=format_reference(d.authors, d.year, d.title, d.venue), label="error", error_type="altered_quote",
            subtype="number_changed", cited_doc=d.id, source_doc=d.id, has_quote=True)

    # ---- unsupported claims: the source exists but says something else
    subs = ["number_changed", "direction_flipped", "scope_inflated"]
    for i in range(COUNTS["unsupported_claim"]):
        d, f = pick()
        sub = subs[i % 3]
        kw = {}
        if sub == "number_changed":
            kw["value"] = _changed_value(rng, f)
        elif sub == "direction_flipped":
            kw["direction"] = flip(f.direction)
        else:
            kw["population"] = f.broader
        add(topic=d.topic, text=claim_text(f, d.authors, d.year, rng.randint(0, 2), **kw),
            reference=format_reference(d.authors, d.year, d.title, d.venue), label="error",
            error_type="unsupported_claim", subtype=sub, cited_doc=d.id, source_doc=d.id)

    # ---- metadata slips: right paper, wrong year or venue
    for i in range(COUNTS["metadata_slip"]):
        d, f = pick()
        if i % 2 == 0:
            yr = d.year + rng.choice([-1, 1])
            add(topic=d.topic, text=claim_text(f, d.authors, yr, rng.randint(0, 2)),
                reference=format_reference(d.authors, yr, d.title, d.venue), label="error",
                error_type="metadata_slip", subtype="wrong_year", cited_doc=d.id, source_doc=d.id)
        else:
            venue = rng.choice([v for v in JOURNALS if v != d.venue])
            add(topic=d.topic, text=claim_text(f, d.authors, d.year, rng.randint(0, 2)),
                reference=format_reference(d.authors, d.year, d.title, venue), label="error",
                error_type="metadata_slip", subtype="wrong_venue", cited_doc=d.id, source_doc=d.id)

    rng.shuffle(out)
    for k, p in enumerate(out):
        p.id = f"p{k:04d}"
    return out


def save_passages(ps: list[Passage], path: str) -> None:
    with open(path, "w") as fh:
        for p in ps:
            fh.write(json.dumps(asdict(p)) + "\n")


def load_passages(path: str) -> list[Passage]:
    return [Passage(**json.loads(l)) for l in open(path) if l.strip()]
