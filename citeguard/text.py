"""Small text utilities: normalising, parsing references and in-text citations, fuzzy matching."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

_REF = re.compile(r"^\s*(?:[-*]\s+|\d+\.\s+)?(?P<authors>.+?)\s*\((?P<year>\d{4})[a-z]?\)\.\s*(?P<title>.+?)\.\s+(?P<venue>[^.]+?)\.?\s*$")
_SURNAME = re.compile(r"([A-Z][A-Za-z'À-ſ]+(?:-[A-Z][A-Za-z'À-ſ]+)?),\s*(?:[A-Z]\.\s*)+")
_QUOTE = re.compile(r"[\"“]([^\"”]{12,})[\"”]")
_PAREN_CITE = re.compile(r"\(([^()]*?\b(?:19|20)\d{2}[a-z]?)\)")
_NARR_CITE = re.compile(r"((?:[A-Z][A-Za-z'\-]+)(?:\s+(?:and|&)\s+[A-Z][A-Za-z'\-]+|\s+et al\.)?)\s+\(((?:19|20)\d{2})\)")


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("–", "-").replace("—", "-")
    s = re.sub(r"[^a-z0-9%'\- ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def parse_reference(ref: str) -> dict | None:
    m = _REF.match(ref.strip())
    if not m:
        return None
    authors = m.group("authors").strip()
    surnames = _SURNAME.findall(authors + " ")
    if not surnames:
        surnames = [authors.rstrip(",. ")]
    title = m.group("title").strip()
    if title.endswith("."):
        title = title[:-1]
    return {"authors_raw": authors, "surnames": surnames, "year": int(m.group("year")), "title": title,
            "venue": m.group("venue").strip().rstrip(".")}


def quotes_in(text: str) -> list[str]:
    return [q.strip() for q in _QUOTE.findall(text)]


def intext_citations(text: str) -> list[tuple[str, int]]:
    """Return (first-author surname, year) pairs for parenthetical and narrative citations."""
    out = []
    for inner in _PAREN_CITE.findall(text):
        for part in inner.split(";"):
            m = re.match(r"\s*(?:see\s+|e\.g\.,?\s+)?(.+?),?\s+((?:19|20)\d{2})", part)
            if m and re.match(r"[A-Z]", m.group(1)):
                first = re.split(r" and | & | et al", m.group(1))[0].strip().rstrip(",")
                out.append((first, int(m.group(2))))
    for who, yr in _NARR_CITE.findall(text):
        out.append((who.split()[0], int(yr)))
    return out


def best_sentence_match(quote: str, sentences: list[str]) -> tuple[float, int]:
    best, idx = 0.0, -1
    nq = norm(quote)
    for i, s in enumerate(sentences):
        ns = norm(s)
        if nq and nq in ns:
            return 1.0, i
        r = SequenceMatcher(None, nq, ns).ratio()
        if r > best:
            best, idx = r, i
    return best, idx


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])(?<!et al\.)(?<!e\.g\.)(?<!i\.e\.)\s+(?=[A-Z\"“(])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def numbers_in(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text))
