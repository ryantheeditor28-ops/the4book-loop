#!/usr/bin/env python3
"""Story engine: one original "found-note mystery" per day.

Every story fills the approved 62-clause skeleton with fresh slot values.
Sources, in order:
  1. the LLM (free pollinations endpoint) proposes a premise as strict JSON;
     it is validated field-by-field (enums, names, date/number sanity)
  2. any invalid/missing field falls back to the next unused BANK story
     (hand-written to the approved film's bar) — the day's post never fails
     because the LLM had a bad day

Branding policy (design.BRAND): the venue/thing is Paxiul-named unless the
story itself names it.  v1 stories leave the venue unnamed, so signage reads
PAXIUL BOOKS / PAXIUL CAFE.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm

NOW_YEAR = datetime.date.today().year

# ---------------------------------------------------------------- numbers
_ONES = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT",
         "NINE", "TEN", "ELEVEN", "TWELVE", "THIRTEEN", "FOURTEEN", "FIFTEEN",
         "SIXTEEN", "SEVENTEEN", "EIGHTEEN", "NINETEEN"]
_TENS = {2: "TWENTY", 3: "THIRTY", 4: "FORTY", 5: "FIFTY", 6: "SIXTY"}


def year_words(n: int) -> str:
    """1999 -> 'TWENTY-SEVEN'-style gap words are derived from the gap, not
    the year; this converts a 2-digit gap count to caps words."""
    if n < 20:
        return _ONES[n]
    t, o = divmod(n, 10)
    return _TENS[t] + ("- " + _ONES[o] if o else "")


def price_words(p: int) -> str:
    return f"{_ONES[p]} DOLLARS"


ITEMS = [
    ("a folded sheet of yellow legal paper", "a letter"),
    ("a thin air-mail letter, creased soft", "a letter"),
    ("a page torn from a small journal", "a journal page"),
]
CAUSES = ["A SUDDEN HEART ATTACK", "AN ACCIDENT AT THE MILL", "A LONG ILLNESS",
          "A STROKE, ONE QUIET AFTERNOON"]
RIVALS = ["HIS STEPMOTHER", "HIS UNCLE", "HIS BUSINESS PARTNER", "HIS SECOND WIFE",
          "HIS FOREMAN"]
TREASURES = [("THE BONDS", "BEARER BONDS"), ("THE MONEY", "CASH. OLD HUNDREDS."),
             ("THE COINS", "GOLD COINS"), ("THE DEEDS", "SAVINGS BONDS")]
PALETTES = ["classic", "dusk", "sepia", "moss"]
COVERS = list(["rust", "teal", "slate", "forest", "oxblood", "cocoa"])
DAYS = ["TUESDAY", "SATURDAY", "SUNDAY", "THURSDAY"]

# ---------------------------------------------------------------- the bank
# Hand-written to the approved film's bar.  "the $4 Book" (dune4) is the
# approved film itself; the factory marks it used so the first generated
# day ships a NEW story.
BANK = [
    dict(id="dune4", title="The $4 Book", city="SEATTLE", price=4, day="TUESDAY",
         page=142, cover="rust", cover_title="DUNE", palette="classic",
         item=0, owner="ARTHUR P. HALLOWAY", owner_short="ARTHUR HALLOWAY",
         relative="DAVID", rival="ELENA", rival_noun="HIS STEPMOTHER",
         rival_kin="ELENA'S BROTHER", treasure=0, treasure2="A PROPERTY DEED TO A CABIN IN MONTANA",
         place="MONTANA", place_card="THE CABIN DEED", death_year=2005,
         death_cause=0, death_city="TACOMA", note_date="OCTOBER 14TH, 2004"),
    dict(id="mercer-map", title="The $5 Map", city="PORTLAND", price=5, day="SATURDAY",
         page=88, cover="teal", cover_title="IBIS", palette="dusk",
         item=2, owner="WALTER J. MERCER", owner_short="WALTER MERCER",
         relative="DANIEL", rival="MARA", rival_noun="HIS HOUSEKEEPER",
         rival_kin="MARA'S BROTHER", treasure=1, treasure2="A PROPERTY DEED TO A CABIN IN IDAHO",
         place="IDAHO", place_card="THE CABIN DEED", death_year=1999,
         death_cause=0, death_city="EUGENE", note_date="MARCH 3RD, 1998"),
    dict(id="boyd-letter", title="The $3 Letter", city="ASHEVILLE", price=3, day="SUNDAY",
         page=207, cover="forest", cover_title="WILDER", palette="sepia",
         item=1, owner="SAMUEL R. BOYD", owner_short="SAMUEL BOYD",
         relative="MARCUS", rival="COLE", rival_noun="HIS BUSINESS PARTNER",
         rival_kin="COLE'S BROTHER", treasure=1, treasure2="THE DEED TO THE FAMILY FARM IN TENNESSEE",
         place="TENNESSEE", place_card="THE FARM DEED", death_year=2003,
         death_cause=2, death_city="KNOXVILLE", note_date="JUNE 21ST, 2002"),
    dict(id="vaughn-ticket", title="The $6 Ticket", city="SAVANNAH", price=6, day="THURSDAY",
         page=64, cover="oxblood", cover_title="MISTRAL", palette="moss",
         item=0, owner="HENRY O. VAUGHN", owner_short="HENRY VAUGHN",
         relative="PETER", rival="RAY", rival_noun="HIS YOUNGER BROTHER",
         rival_kin="RAY'S SON", treasure=0, treasure2="A LAND GRANT TO AN ORCHARD IN GEORGIA",
         place="GEORGIA", place_card="THE ORCHARD DEED", death_year=2001,
         death_cause=1, death_city="CHARLESTON", note_date="NOVEMBER 2ND, 2000"),
    dict(id="ellery-page", title="The $2 Page", city="TUCSON", price=2, day="SATURDAY",
         page=311, cover="cocoa", cover_title="MESA", palette="sepia",
         item=2, owner="FRANK D. ELLERY", owner_short="FRANK ELLERY",
         relative="TOMMY", rival="DORIS", rival_noun="HIS SECOND WIFE",
         rival_kin="DORIS'S NEPHEW", treasure=2, treasure2="A MINING CLAIM IN ARIZONA",
         place="ARIZONA", place_card="THE MINING CLAIM", death_year=1996,
         death_cause=2, death_city="SANTA FE", note_date="JULY 9TH, 1995"),
    dict(id="hale-sheet", title="The $7 Sheet", city="SPOKANE", price=7, day="TUESDAY",
         page=178, cover="slate", cover_title="ORION", palette="classic",
         item=0, owner="EDWARD M. HALE", owner_short="EDWARD HALE",
         relative="SAM", rival="SLADE", rival_noun="HIS FOREMAN",
         rival_kin="SLADE'S SON", treasure=3, treasure2="A DEED TO A RANCH IN WYOMING",
         place="WYOMING", place_card="THE RANCH DEED", death_year=2008,
         death_cause=1, death_city="MISSOULA", note_date="FEBRUARY 17TH, 2008"),
]

# ---------------------------------------------------------------- LLM spec
PROMPT = """Write an original "found-note mystery" premise for a short stickman video, as STRICT JSON with exactly these fields:
{"city": "US city, uppercase", "price": 2-9, "day": "TUESDAY|SATURDAY|SUNDAY|THURSDAY", "page": 50-380,
 "cover_title": "fake old book title, 3-7 uppercase letters, no spaces",
 "cover": "rust|teal|slate|forest|oxblood|cocoa", "palette": "classic|dusk|sepia|moss",
 "item": 0-2, "owner": "deceased man full name uppercase with middle initial",
 "owner_short": "first + last uppercase", "relative": "son first name uppercase",
 "rival": "first name uppercase", "rival_noun": "HIS STEPMOTHER|HIS UNCLE|HIS BUSINESS PARTNER|HIS SECOND WIFE|HIS FOREMAN",
 "rival_kin": "POSSESSIVE like 'MARA'S BROTHER' uppercase",
 "treasure": 0-3, "treasure2": "a property deed / land grant / mining claim phrase with a US state, uppercase",
 "place": "state uppercase", "place_card": "2-3 word card like THE CABIN DEED",
 "death_year": 1975-2008, "death_cause": 0-3, "death_city": "US city uppercase",
 "note_date": "MONTH DTH, YYYY before the death year"}
The story: a man buys a battered book for the price, finds hidden writing, tracks down the late owner's son, the son finds the hiding spot his father described. Vary every field. JSON only."""


def _words_ok(s):
    return bool(re.fullmatch(r"[A-Z][A-Z .'\-]*[A-Z.]", s or ""))


def validate(d: dict) -> dict | None:
    """Field-by-field validation; returns a normalized spec or None."""
    try:
        spec = dict(id=str(d.get("id") or "")[:40] or "llm",
                    title=str(d["title"])[:60],
                    city=d["city"].strip().upper(),
                    price=int(d["price"]), day=d["day"].strip().upper(),
                    page=int(d["page"]), cover=d["cover"], palette=d["palette"],
                    cover_title=re.sub(r"[^A-Z]", "", d["cover_title"].upper()),
                    item=int(d["item"]), owner=d["owner"].strip().upper(),
                    owner_short=d["owner_short"].strip().upper(),
                    relative=d["relative"].strip().upper(),
                    rival=d["rival"].strip().upper(),
                    rival_noun=d["rival_noun"].strip().upper(),
                    rival_kin=d["rival_kin"].strip().upper(),
                    treasure=int(d["treasure"]), treasure2=d["treasure2"].strip().upper(),
                    place=d["place"].strip().upper(), place_card=d["place_card"].strip().upper(),
                    death_year=int(d["death_year"]), death_cause=int(d["death_cause"]),
                    death_city=d["death_city"].strip().upper(),
                    note_date=d["note_date"].strip().upper())
    except (KeyError, TypeError, ValueError):
        return None
    ok = (spec["city"] and _words_ok(spec["city"])
          and 2 <= spec["price"] <= 9 and spec["day"] in DAYS
          and 50 <= spec["page"] <= 380 and spec["cover"] in COVERS
          and spec["palette"] in PALETTES and 3 <= len(spec["cover_title"]) <= 7
          and 0 <= spec["item"] < len(ITEMS) and _words_ok(spec["owner"])
          and _words_ok(spec["owner_short"]) and _words_ok(spec["relative"])
          and _words_ok(spec["rival"]) and spec["rival_noun"] in RIVALS
          and _words_ok(spec["rival_kin"]) and 0 <= spec["treasure"] < len(TREASURES)
          and 8 <= len(spec["treasure2"]) <= 70 and _words_ok(spec["place"])
          and 2 <= len(spec["place_card"]) <= 24
          and 1975 <= spec["death_year"] <= 2008
          and 0 <= spec["death_cause"] < len(CAUSES) and _words_ok(spec["death_city"])
          and 8 <= len(spec["note_date"]) <= 22)
    return spec if ok else None


def finalize(spec: dict) -> dict:
    """Derive the computed fields (gap words, note lines, cards, captions)."""
    s = dict(spec)
    s["years_num"] = max(10, NOW_YEAR - s["death_year"])
    s["years"] = year_words(s["years_num"])
    s["price_str"] = price_words(s["price"])
    s["item_text"], s["item_noun"] = ITEMS[s["item"]]
    s["death_cause_text"] = CAUSES[s["death_cause"]]
    s["treasure_word"], s["treasure_found"] = TREASURES[s["treasure"]]
    s["reply"] = "WHO IS THIS? HOW DO YOU HAVE MY FATHER'S HANDWRITING?"
    s["shop_sign"] = "PAXIUL BOOKS"     # venue unnamed in the narration
    s["cafe_sign"] = "PAXIUL CAFE"      # cafe unnamed in the narration
    s["dad_word"] = "DAD"
    s["hook"] = (f"A {price_words(s['price']).lower()} book from {s['city'].title()}. "
                 f"A note hidden in the pages for {s['years_num']} years. "
                 f"What it led to, nobody could have guessed.")
    s["caption"] = (f"{s['title']}\n\n{s['hook']}\n\n"
                    "Follow for one short story every day.\n"
                    "#storytime #shortstory #booktok #hiddenletter #animation #stickman #shorts")
    return s


def from_bank(used: set) -> dict | None:
    for st in BANK:
        if st["id"] not in used:
            return finalize(dict(st))
    return None


def from_llm(used: set, seed: int) -> dict | None:
    """LLM premise -> validated + finalized spec, or None."""
    raw = llm.ask_json(PROMPT + f"\nSeed variation #{seed}. JSON only.", seed=seed)
    if not raw:
        return None
    spec = validate(raw)
    if spec is None:
        return None
    if spec["owner_short"] in {b["owner_short"] for b in BANK}:
        return None
    spec["id"] = f"llm-{seed}-{spec['owner_short'].split()[0].lower()}"
    return finalize(spec)


def next_story(used: list, attempt: int = 0) -> dict:
    """The story of the day: LLM first (validated), bank as the guaranteed
    fallback.  Never repeats a used id until the bank is exhausted."""
    used_set = set(used)
    seed = int(datetime.date.today().strftime("%Y%m%d")) * 10 + attempt
    spec = from_llm(used_set, seed)
    if spec is not None:
        return spec, "llm"
    spec = from_bank(used_set)
    if spec is not None:
        return spec, "bank"
    # bank exhausted: recycle (drop the oldest half of the used list)
    return from_bank(set(b["id"] for b in BANK[3:])), "bank-recycled"


if __name__ == "__main__":
    spec, src = next_story([])
    print(f"source: {src}")
    print(json.dumps(spec, indent=2, ensure_ascii=True)[:900])
