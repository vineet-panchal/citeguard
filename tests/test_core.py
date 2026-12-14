import os
import tempfile

import pytest

from citeguard.catalog import Catalog
from citeguard.checkers import check_catalog, check_citeguard, claim_part, number_guard
from citeguard.library import build_library, doc_reference, format_reference, intext
from citeguard.passages import COUNTS, build_passages
from citeguard.review import review_document
from citeguard.text import intext_citations, parse_reference


@pytest.fixture(scope="module")
def lib():
    docs = build_library()
    return docs, Catalog(docs), build_passages(docs)


def test_deterministic(lib):
    docs, _, ps = lib
    assert [d.title for d in build_library()] == [d.title for d in docs]
    assert [p.text for p in build_passages(docs)] == [p.text for p in ps]
    assert len(ps) == sum(COUNTS.values())


def test_reference_roundtrip(lib):
    docs, _, _ = lib
    for d in docs:
        p = parse_reference(doc_reference(d))
        assert p is not None, doc_reference(d)
        assert p["title"] == d.title and p["year"] == d.year
        if d.doc_type != "decision":
            assert p["surnames"] == d.surnames()


def test_catalog_has_no_false_alarms_on_correct_passages(lib):
    _, cat, ps = lib
    for p in ps:
        if p.label == "ok":
            assert check_catalog(p.text, p.reference, cat)["verdict"] == "ok", p.text


def test_catalog_catches_what_it_should(lib):
    _, cat, ps = lib
    for p in ps:
        if p.error_type in ("fabricated_source", "misattributed", "fabricated_quote", "altered_quote", "metadata_slip"):
            assert check_catalog(p.text, p.reference, cat)["verdict"] == "flag", (p.error_type, p.text)


def test_fabricated_titles_never_collide(lib):
    docs, _, ps = lib
    titles = {d.title for d in docs}
    for p in ps:
        if p.error_type == "fabricated_source":
            assert parse_reference(p.reference)["title"] not in titles


def test_wrong_source_really_is_wrong(lib):
    docs, cat, ps = lib
    for p in ps:
        if p.error_type == "wrong_source":
            assert p.cited_doc != p.source_doc


def test_number_guard():
    docs = build_library()
    d = docs[0]
    f = d.findings[0]
    idx = d.finding_sentence_idx[0] + 1
    claim = f"Something changed by {f.value:g}% in {f.population} ({intext(d.authors, d.year)})."
    assert number_guard(claim, d, [idx]) == [] or str(int(f.value)) not in d.sentences[idx - 1]
    assert number_guard(claim.replace(f"{f.value:g}%", "97%"), d, [idx]) == ["97"]


def test_claim_part_strips_quotes():
    t = 'X fell by 9% (A, 2020). As the authors put it, "This is a quoted sentence about things."'
    assert '"' not in claim_part(t)


def test_intext_citations():
    t = "Visits fell (Okafor and Lindqvist, 2021; Haddad et al., 2019). Brennan (2018) found more."
    assert intext_citations(t) == [("Okafor", 2021), ("Haddad", 2019), ("Brennan", 2018)]


def test_citeguard_with_fake_judge(lib):
    _, cat, ps = lib
    p = next(p for p in ps if p.error_type == "fabricated_source")
    r = check_citeguard(p.text, p.reference, cat, "fake:ok")
    assert r["verdict"] == "flag" and r["llm_calls"] == 0          # caught before any model call
    p = next(p for p in ps if p.error_type == "unsupported_claim" and p.subtype == "number_changed")
    assert check_citeguard(p.text, p.reference, cat, "fake:flag")["verdict"] == "flag"


def test_review_document(lib):
    docs, cat, _ = lib
    d = next(x for x in docs if x.doc_type == "journal")
    f = d.findings[0]
    md = (f"## Section\n\nIt changed by {f.value:g}% ({intext(d.authors, d.year)}). "
          f"Costs fell by 40% (Nobody, 2020). It saved $3 million.\n\n## References\n\n"
          f"- {doc_reference(d)}\n- Nobody, A. (2020). An invented paper. Journal of Nothing.\n")
    rep = review_document(md, cat, "fake:ok")
    refs = {r["reference"][:6]: r["issues"] for r in rep["references"]}
    assert any("nonexistent_source" in v for v in refs.values())
    issues = [i for s in rep["sentences"] for i in s["issues"]]
    assert "unsourced_figure" in issues and "nonexistent_source" in issues


def test_split_sentences_keeps_et_al():
    from citeguard.text import split_sentences
    assert split_sentences("Ferreira et al. (2018) reported 22%. Then Novak (2024) found 28%.") == [
        "Ferreira et al. (2018) reported 22%.", "Then Novak (2024) found 28%."]
