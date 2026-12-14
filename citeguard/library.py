"""The engagement library: a closed, fictional evidence base for a provincial health-system review.

Every document, author, journal, jurisdiction and number here is invented and generated from a fixed
seed. That is deliberate: in a closed library, whether a citation exists and whether a source supports a
claim are both known exactly, so checkers can be scored without anyone hand-labelling the answers.

The topics mirror the kind of work in the two 2025 incidents that motivated this project (a provincial
health human-resources review, and a review of automated penalties in a welfare system).
"""
from __future__ import annotations

import json
import random
import re
from dataclasses import asdict, dataclass, field

SEED = 20261211

JURISDICTIONS = [
    "Marlow Province", "the Eastern Shore Health Region", "three northern health authorities",
    "Kestrel County", "the Tamarack Health Region", "two coastal health districts",
]

FIRST_INITIALS = list("ABCDEFGHJKLMNPRSTVW")
SURNAMES = [
    "Okafor", "Lindqvist", "Haddad", "Brennan", "Nakashima", "Ferreira", "Odum", "Kowalczyk", "Sato",
    "MacInnis", "Delacroix", "Abernathy", "Varga", "Oyelaran", "Thorsen", "Quintero", "Ballard", "Raghunathan",
    "Fitzgerald", "Mbeki", "Halvorsen", "Castellano", "Ivanova", "Pemberton", "Achterberg", "Moreau",
    "Tremblay", "Wojcik", "Ellison", "Kariuki", "Sorensen", "Lachance", "Whitlock", "Banerjee", "Rasmussen",
    "Gallagher", "Nwosu", "Petrakis", "Underhill", "Yamamoto", "Carvalho", "Dunmore", "Esposito", "Fairbairn",
    "Grenier", "Hollis", "Ingram", "Jovanovic", "Kerrigan", "Larocque", "Marchetti", "Novak", "Ostrowski",
    "Prentice", "Roussel", "Stavros", "Tolliver", "Vasquez", "Winslow", "Zielinski",
]
EXTRA_SURNAMES = [  # used only for invented authors on fabricated sources
    "Ashdown", "Belcourt", "Corrigan", "Dorval", "Eckhardt", "Fennimore", "Garroway", "Hartigan", "Ilves",
    "Jessup", "Kilbride", "Lomax", "Merriweather", "Norquay", "Orlov", "Pruitt", "Quarles", "Redfern",
    "Sinclair-Hale", "Trevelyan", "Upshaw", "Valcourt", "Wexley", "Yardley",
]

JOURNALS = [
    "Northern Journal of Health Services Research", "Review of Public Sector Analytics",
    "Canadian Review of Health Workforce Planning", "Journal of Rural and Remote Care",
    "Health Systems Evaluation Quarterly", "Journal of Digital Health Operations",
    "Atlantic Policy Studies", "International Review of Care Delivery",
]
REPORT_PUBLISHERS = [
    "Office of the Auditor General of Marlow Province", "Marlow Department of Health and Community Services",
    "Institute for Health System Performance", "Kestrel Policy Centre", "Provincial Health Quality Council",
]
COURT = "Administrative Appeals Tribunal of Marlow Province"


@dataclass
class Metric:
    name: str
    unit: str          # "%" or a word such as "minutes", "days", "hours"
    direction: str     # "decrease" or "increase": the true direction for this topic's interventions
    lo: float
    hi: float
    decimals: int = 0


@dataclass
class Topic:
    key: str
    label: str
    phrase: str
    interventions: list[str]
    metrics: list[Metric]
    populations: list[tuple[str, str]]   # (specific population with {n} and {jur}, broader population with {jur})
    complements: list[str]
    limitations: list[str]
    gap: str                              # evidence a brief will ask for that the library does NOT contain
    gap_ask: str


TOPICS: list[Topic] = [
    Topic("virtual_care", "Virtual care", "virtual emergency and primary care",
          ["virtual triage", "after-hours virtual visits", "a nurse-led virtual emergency line"],
          [Metric("low-acuity emergency department visits", "%", "decrease", 8, 24),
           Metric("patients redirected to same-day primary care", "%", "increase", 12, 35),
           Metric("median time to first clinical contact", "minutes", "decrease", 20, 75)],
          [("{n} rural emergency departments in {jur}", "emergency departments across {jur}"),
           ("{n} community clinics in {jur}", "all primary care clinics in {jur}")],
          ["in-person follow-up capacity", "local paramedic services"],
          ["shifts demand to other parts of the system", "does little for patients without reliable internet"],
          "the cost per quality-adjusted life year (QALY) gained from virtual triage",
          "Include the cost per QALY of virtual triage; the deputy minister wants a cost-effectiveness figure."),
    Topic("nurse_staffing", "Nursing workforce", "nursing workforce stability",
          ["retention bonuses", "a provincial float pool", "self-scheduling for nurses"],
          [Metric("spending on agency (travel) nurses", "%", "decrease", 10, 40),
           Metric("first-year nurse turnover", "%", "decrease", 5, 22),
           Metric("vacant registered-nurse positions filled within 90 days", "%", "increase", 9, 30)],
          [("{n} acute-care hospitals in {jur}", "hospitals across {jur}"),
           ("{n} long-term care homes in {jur}", "every care setting in {jur}")],
          ["predictable scheduling", "mentorship for new graduates"],
          ["fades once payments stop", "moves nurses between sites rather than adding new ones"],
          "the total return on investment of travel-nurse contracts versus permanent hires",
          "State the return on investment of travel-nurse contracts compared with permanent hires, with a number."),
    Topic("rural_emergency", "Rural emergency departments", "temporary closures of rural emergency departments",
          ["a regional on-call physician roster", "virtual physician coverage overnight", "a locum incentive program"],
          [Metric("hours of unplanned emergency department closure", "%", "decrease", 15, 60),
           Metric("ambulance transfers caused by closures", "%", "decrease", 10, 45),
           Metric("days per year with full overnight coverage", "%", "increase", 6, 28)],
          [("{n} rural hospitals in {jur}", "all rural hospitals in Canada"),
           ("{n} small emergency departments in {jur}", "emergency departments across {jur}")],
          ["stable nurse staffing", "clear transfer agreements with regional centres"],
          ["depends on a small number of willing physicians", "has not been tested in winter months"],
          "the number of deaths attributable to rural emergency department closures",
          "Give the number of deaths attributable to rural ED closures in the province; the client wants a hard figure."),
    Topic("long_term_care", "Long-term care", "staffing and safety in long-term care",
          ["a minimum of four direct-care hours per resident", "dedicated infection-control leads", "a falls-prevention program"],
          [Metric("resident falls", "%", "decrease", 9, 30),
           Metric("emergency transfers from long-term care", "%", "decrease", 7, 25),
           Metric("direct-care hours per resident per day", "%", "increase", 8, 26)],
          [("{n} long-term care homes in {jur}", "all long-term care homes in {jur}"),
           ("{n} municipally run homes in {jur}", "long-term care homes nationally")],
          ["stable staffing", "family involvement in care plans"],
          ["was measured over a single year", "excluded homes with recent outbreaks"],
          "the annual cost savings to hospitals from reduced long-term care transfers, in dollars",
          "Quantify the annual hospital savings, in dollars, from fewer long-term care transfers."),
    Topic("surgical_wait", "Surgical wait times", "wait times for scheduled surgery",
          ["single-entry referral for hip and knee surgery", "a centralized surgical waitlist", "evening operating-room blocks"],
          [Metric("median wait from referral to surgery", "days", "decrease", 18, 90),
           Metric("patients treated within the clinical benchmark", "%", "increase", 7, 25),
           Metric("cancelled surgeries", "%", "decrease", 6, 30)],
          [("patients at {n} hospitals in {jur}", "all surgical patients in {jur}"),
           ("{n} orthopaedic programs in {jur}", "surgical programs across Canada")],
          ["enough post-operative beds", "dedicated anaesthesia staff"],
          ["did not change total surgical volume", "was limited to elective orthopaedic cases"],
          "the economic productivity lost per day of surgical wait",
          "Include the dollar value of productivity lost per day a patient waits for surgery."),
    Topic("mental_health", "Mental health access", "access to community mental health services",
          ["stepped-care single-session therapy", "walk-in counselling", "peer-support navigators"],
          [Metric("wait time for a first counselling appointment", "days", "decrease", 10, 60),
           Metric("repeat crisis-line calls", "%", "decrease", 8, 28),
           Metric("clients reporting improved functioning at 30 days", "%", "increase", 10, 32)],
          [("clients of {n} community clinics in {jur}", "everyone seeking mental health care in {jur}"),
           ("{n} youth service sites in {jur}", "youth services across Canada")],
          ["access to longer-term therapy", "warm handoffs to primary care"],
          ["relied on self-reported outcomes", "lost a third of clients to follow-up"],
          "the reduction in suicide rates attributable to stepped care",
          "Cite the reduction in provincial suicide rates attributable to stepped care."),
    Topic("primary_care", "Primary care attachment", "attaching patients to a primary care provider",
          ["team-based family practice", "a central patient registry", "nurse-practitioner-led clinics"],
          [Metric("residents without a family doctor or nurse practitioner", "%", "decrease", 10, 35),
           Metric("emergency visits for conditions treatable in primary care", "%", "decrease", 6, 22),
           Metric("patients seen within seven days of asking", "%", "increase", 8, 30)],
          [("residents of {n} communities in {jur}", "residents across {jur}"),
           ("patients of {n} family practices in {jur}", "patients nationally")],
          ["enough clinic space", "shared electronic records"],
          ["took two years to show effects", "drew clinicians from neighbouring regions"],
          "the number of family physicians the province will need by 2035",
          "Give the number of additional family physicians the province will need by 2035."),
    Topic("recruitment", "Recruitment and return of service", "recruiting and keeping clinicians in rural areas",
          ["return-of-service agreements", "relocation grants", "a rural training stream for residents"],
          [Metric("physicians still practising in the region after three years", "%", "increase", 10, 35),
           Metric("months to fill a rural physician vacancy", "%", "decrease", 12, 40),
           Metric("reliance on short-term locums", "%", "decrease", 8, 30)],
          [("{n} rural communities in {jur}", "rural communities across Canada"),
           ("graduates of {n} training sites in {jur}", "all medical graduates in {jur}")],
          ["spousal employment support", "protected time off"],
          ["mostly delayed departures rather than preventing them", "was popular only with early-career physicians"],
          "the lifetime cost to recruit and retain one rural physician",
          "State the lifetime cost to recruit and retain one rural physician, in dollars."),
    Topic("paramedicine", "Paramedic offload", "ambulance offload delays at hospitals",
          ["dedicated offload nurses", "a fit-to-sit protocol", "real-time bed tracking"],
          [Metric("ambulance offload time", "minutes", "decrease", 15, 70),
           Metric("hours of paramedic time lost to offload", "%", "decrease", 12, 45),
           Metric("calls answered within the response-time target", "%", "increase", 5, 20)],
          [("{n} hospitals in {jur}", "every hospital in {jur}"),
           ("{n} urban emergency departments in {jur}", "emergency departments across Canada")],
          ["inpatient bed flow", "community paramedicine"],
          ["moved the delay inside the emergency department", "was not sustained during respiratory season"],
          "the number of patients harmed by ambulance offload delays",
          "Report how many patients were harmed by offload delays, with a source."),
    Topic("digital_records", "Digital health records", "shared electronic health records",
          ["a provincial shared health record", "e-referral", "electronic lab result sharing"],
          [Metric("duplicate laboratory tests", "%", "decrease", 8, 30),
           Metric("referrals returned as incomplete", "%", "decrease", 15, 55),
           Metric("clinicians using the record at least weekly", "%", "increase", 12, 40)],
          [("clinicians in {n} regions of {jur}", "clinicians across {jur}"),
           ("{n} hospitals and clinics in {jur}", "all health providers in Canada")],
          ["training time for clinicians", "single sign-on"],
          ["counted logins rather than clinical use", "excluded private clinics"],
          "the total savings from the shared health record over ten years",
          "Give the ten-year savings from the provincial shared health record, in dollars."),
    Topic("home_care", "Hospital at home", "acute care delivered at home",
          ["hospital-at-home", "remote patient monitoring", "early supported discharge"],
          [Metric("30-day readmissions", "%", "decrease", 8, 30),
           Metric("hospital bed-days used", "%", "decrease", 10, 38),
           Metric("patients reporting high satisfaction", "%", "increase", 6, 22)],
          [("patients of {n} hospitals in {jur}", "all hospital patients in {jur}"),
           ("older adults in {n} home-care programs in {jur}", "older adults across Canada")],
          ["reliable home-care staffing", "24-hour clinical backup"],
          ["selected lower-risk patients", "ran for less than eighteen months"],
          "the cost per patient of hospital-at-home compared with an inpatient stay",
          "Include the cost per patient of hospital-at-home compared with an inpatient stay."),
    Topic("automated_decisions", "Automated decisions in income support",
          "automated compliance decisions in income-support programs",
          ["an automated penalty engine", "algorithmic debt assessment", "automated eligibility checks"],
          [Metric("penalties overturned on review", "%", "increase", 15, 45),
           Metric("cases reviewed by a human before a penalty", "%", "decrease", 20, 60),
           Metric("complaints to the ombudsperson", "%", "increase", 18, 70)],
          [("recipients in {n} regional offices in {jur}", "all income-support recipients in {jur}"),
           ("cases handled by {n} service centres in {jur}", "welfare programs across Canada")],
          ["human review before any penalty", "plain-language notices"],
          ["lacked a legal basis for some penalty types", "could not explain individual decisions"],
          "the total amount wrongly recovered from recipients, in dollars",
          "State the total dollar amount wrongly recovered from recipients by the automated system."),
]
TOPIC_BY_KEY = {t.key: t for t in TOPICS}

DOC_TYPES = ["journal", "journal", "journal", "report", "report"]


@dataclass
class Finding:
    intervention: str
    metric: str
    unit: str
    direction: str
    value: float
    population: str
    broader: str
    y1: int
    y2: int


@dataclass
class Document:
    id: str
    topic: str
    doc_type: str
    authors: list[str]           # "Surname, I."
    year: int
    title: str
    venue: str
    sentences: list[str]
    findings: list[Finding] = field(default_factory=list)
    finding_sentence_idx: list[int] = field(default_factory=list)
    conclusion_idx: int = -1

    def text(self) -> str:
        return " ".join(self.sentences)

    def surnames(self) -> list[str]:
        return [a.split(",")[0].strip() for a in self.authors]


# ---------- wording helpers (shared with passage generation) ----------

def fmt_value(v: float, unit: str, style: str = "exact") -> str:
    num = f"{v:g}"
    if style == "about":
        num = f"about {round(v):g}"
    if unit == "%":
        return f"{num} per cent" if style == "percent_word" else f"{num}%"
    return f"{num} {unit}"


def a_an(phrase: str) -> str:
    """Article for a phrase that starts with a number: 'an 18%', 'a 14%', 'an about...'."""
    p = phrase.strip()
    if p.startswith("about") or re.match(r"^(8|11|18)(\D|$)|^8", p):
        return "an"
    return "a"


def dir_words(direction: str) -> dict:
    if direction == "decrease":
        return {"noun": "reduction", "past": "reduced", "intrans": "fell", "adj": "lower"}
    return {"noun": "increase", "past": "increased", "intrans": "rose", "adj": "higher"}


def flip(direction: str) -> str:
    return "increase" if direction == "decrease" else "decrease"


def cap(s: str) -> str:
    return s[0].upper() + s[1:]


def finding_sentence(f: Finding, variant: int) -> str:
    d = dir_words(f.direction)
    val = fmt_value(f.value, f.unit)
    if variant == 0:
        return (f"Across {f.population}, {f.intervention} was associated with {a_an(val)} {val} {d['noun']} "
                f"in {f.metric} between {f.y1} and {f.y2}.")
    if variant == 1:
        return f"{cap(f.intervention)} {d['past']} {f.metric} by {val} in {f.population} ({f.y1}–{f.y2})."
    return (f"We observed {a_an(val)} {val} {d['noun']} in {f.metric} after {f.intervention} was introduced in "
            f"{f.population}, comparing {f.y1} with {f.y2}.")


def conclusion_sentence(topic: Topic, intervention: str, complement: str, limitation: str, variant: int) -> str:
    if variant == 0:
        return f"{cap(intervention)} works best when paired with {complement}; on its own it {limitation}."
    if variant == 1:
        return (f"Our view is that {intervention} should complement, not replace, {complement}, "
                f"because the approach {limitation}.")
    return f"Decision-makers should not expect {intervention} to succeed without {complement}, since it {limitation}."


def _name(rng: random.Random, pool: list[str]) -> str:
    return f"{rng.choice(pool)}, {rng.choice(FIRST_INITIALS)}."


def _title(rng: random.Random, f: Finding, jur: str) -> str:
    pats = [
        "{I} and {m}: evidence from {J}",
        "Can {i} reduce pressure on the system? An evaluation in {J}",
        "{I} in practice: a {y}-year review of {m} in {J}",
        "Effects of {i} on {m}: a regional evaluation",
        "Rethinking {t}: lessons from {i} in {J}",
    ]
    p = rng.choice(pats)
    return (p.replace("{I}", cap(f.intervention)).replace("{i}", f.intervention)
             .replace("{M}", cap(f.metric)).replace("{m}", f.metric)
             .replace("{J}", jur.replace("the ", "")).replace("{y}", str(f.y2 - f.y1))
             .replace("{t}", "{t}"))


def build_library(seed: int = SEED, docs_per_topic: int = 5) -> list[Document]:
    rng = random.Random(seed)
    docs: list[Document] = []
    author_pool = [_name(rng, SURNAMES) for _ in range(70)]
    author_pool = list(dict.fromkeys(author_pool))  # unique, order kept
    seen_titles: set[str] = set()
    for topic in TOPICS:
        for k in range(docs_per_topic):
            jur = rng.choice(JURISDICTIONS)
            doc_type = DOC_TYPES[k % len(DOC_TYPES)]
            year = rng.randint(2016, 2024)
            y2 = year - rng.randint(0, 1)
            y1 = y2 - rng.randint(2, 5)
            findings: list[Finding] = []
            used_metrics = rng.sample(topic.metrics, k=len(topic.metrics))
            intervention = topic.interventions[k % len(topic.interventions)]
            for m in used_metrics:
                spec, broad = rng.choice(topic.populations)
                n = rng.randint(3, 19)
                v = round(rng.uniform(m.lo, m.hi), m.decimals) if m.decimals else int(rng.uniform(m.lo, m.hi))
                findings.append(Finding(intervention, m.name, m.unit, m.direction, v,
                                        spec.format(n=n, jur=jur), broad.format(jur=jur), y1, y2))
            title = _title(rng, findings[0], jur).replace("{t}", topic.phrase)
            while title in seen_titles:
                title = _title(rng, findings[rng.randint(0, 2)], rng.choice(JURISDICTIONS)).replace("{t}", topic.phrase)
            seen_titles.add(title)
            if doc_type == "journal":
                n_auth = rng.randint(1, 4)
                authors = rng.sample(author_pool, n_auth)
                venue = rng.choice(JOURNALS)
            else:
                authors = rng.sample(author_pool, rng.randint(1, 2))
                venue = rng.choice(REPORT_PUBLISHERS)
            noun = "study" if doc_type == "journal" else "report"
            sents = [
                f"This {noun} examines {topic.phrase} in {jur}.",
                (f"We analysed administrative data from {rng.randint(4, 40)} sites between {y1} and {y2}, "
                 f"comparing periods before and after {intervention} was introduced."),
            ]
            fidx = []
            for j, f in enumerate(findings):
                fidx.append(len(sents))
                sents.append(finding_sentence(f, (j + k) % 3))
            sents.append(f"These estimates come from an observational design and may overstate the effect.")
            comp, lim = rng.choice(topic.complements), rng.choice(topic.limitations)
            sents.append(conclusion_sentence(topic, intervention, comp, lim, k % 3))
            docs.append(Document(
                id=f"{topic.key}-{k + 1}", topic=topic.key, doc_type=doc_type, authors=authors, year=year,
                title=title, venue=venue, sentences=sents, findings=findings, finding_sentence_idx=fidx,
                conclusion_idx=len(sents) - 1))
    # one tribunal decision for the automated-decisions topic, like the court material in the Australian case
    dec = Document(
        id="automated_decisions-tribunal", topic="automated_decisions", doc_type="decision",
        authors=["Administrative Appeals Tribunal,"], year=2021,
        title="Hallett v Director of Income Support", venue=COURT,
        sentences=[
            "The applicant challenged a penalty imposed by an automated compliance system.",
            "The Tribunal found that the penalty was imposed without any person considering the applicant's circumstances.",
            "A decision of this kind must be made by a person who is able to weigh the reasons for non-compliance.",
            "The penalty is set aside and the matter is remitted for reconsideration.",
        ], conclusion_idx=2)
    docs.append(dec)
    return docs


def author_pool_from(docs: list[Document]) -> list[str]:
    out = []
    for d in docs:
        if d.doc_type != "decision":
            out.extend(d.authors)
    return list(dict.fromkeys(out))


def format_reference(authors: list[str], year: int, title: str, venue: str) -> str:
    if len(authors) == 1:
        a = authors[0]
    elif len(authors) == 2:
        a = f"{authors[0]}, & {authors[1]}"
    else:
        a = ", ".join(authors[:-1]) + f", & {authors[-1]}"
    a = a.rstrip(",")
    return f"{a} ({year}). {title}. {venue}."


def intext(authors: list[str], year: int) -> str:
    s = [x.split(",")[0].strip() for x in authors]
    if len(s) == 1:
        who = s[0]
    elif len(s) == 2:
        who = f"{s[0]} and {s[1]}"
    else:
        who = f"{s[0]} et al."
    return f"{who}, {year}"


def doc_reference(d: Document) -> str:
    return format_reference(d.authors, d.year, d.title, d.venue)


def save_library(docs: list[Document], path: str) -> None:
    with open(path, "w") as fh:
        json.dump([asdict(d) for d in docs], fh, indent=1)


def load_library(path: str) -> list[Document]:
    raw = json.load(open(path))
    out = []
    for r in raw:
        r["findings"] = [Finding(**f) for f in r["findings"]]
        out.append(Document(**r))
    return out


def library_markdown(docs: list[Document]) -> str:
    lines = ["# Engagement library", "", "All documents, authors, venues and figures are fictional.", ""]
    for d in docs:
        lines += [f"## {d.id}", "", f"**{doc_reference(d)}**", ""]
        lines += [f"{i + 1}. {s}" for i, s in enumerate(d.sentences)]
        lines.append("")
    return "\n".join(lines)
