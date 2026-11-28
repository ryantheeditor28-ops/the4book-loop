#!/usr/bin/env python3
"""The approved 62-clause narration skeleton as slot templates.

Rhythm, act structure, cliffhangers and the emotional beats are the approved
film's — they are the channel's voice.  A story spec fills the slots (city,
price, book title, found item, names, dates, treasure, states, years), so
every day is a new story in the same proven cadence.
"""

def clauses(s: dict) -> list[str]:
    pw = s["price_str"]
    return [
        # -- prologue: the shop -------------------------------------------------
        f"LAST {s['day']}, I WANDERED INTO A USED BOOKSTORE IN {s['city']}.",
        "THE KIND OF STORE WHERE THE SHELVES LEAN A LITTLE,",
        "LIKE THEY'RE TIRED OF HOLDING STORIES.",
        "IT SMELLED LIKE DUST AND VANILLA.",
        "ON A CROWDED SHELF",
        f"SAT A BATTERED PAPERBACK COPY OF {s['cover_title']}.",
        "SPINE CRACKED, CORNERS SOFT.",
        f"{pw}. I ALMOST PUT",
        "IT BACK.",
        "BUT THOSE WORN EDGES FELT LOVED.",
        f"SO I BOUGHT IT. {pw}.",
        "I'VE PAID MORE FOR A COFFEE I DIDN'T EVEN FINISH.",
        # -- the note ------------------------------------------------------------
        "AT HOME, I FLIPPED IT OPEN",
        f"TO PAGE {s['page']}...",
        f"AND {s['item_text'].upper()} SLIPPED OUT.",
        "IT WASN'T A BOOKMARK.",
        f"IT WAS {s['item_noun'].upper()}, DATED {s['note_date']}.",
        f"IT READ: {s['relative']},",
        f"I HID {s['treasure_word']} IN THE HOLLOW LEG OF THE OLD WORKBENCH IN THE GARAGE.",
        f"I DON'T TRUST {s['rival']}.",
        "IF ANYTHING HAPPENS TO ME, CHECK THE LEG. DO NOT SELL THE HOUSE UNTIL YOU CHECK.",
        "LOVE, DAD.",
        "I FROZE. I WAS HOLDING SOMEONE'S FAMILY",
        "SECRET LIKE A LIVE GRENADE.",
        "INSIDE THE COVER, A FAINT RED STAMP.",
        f"EX LIBRIS: {s['owner']}.",
        # -- the search ------------------------------------------------------------
        "I COULDN'T JUST SHELVE IT.",
        "SO I BECAME AN INTERNET DETECTIVE.",
        "NO WILL. NO BANK ACCOUNTS.",
        "JUST OBITUARIES AND OLD RECORDS.",
        "THREE HOURS LATER, I FOUND HIM.",
        f"{s['owner_short']}. DIED IN {s['death_year']}, IN {s['death_city']}.",
        f"SURVIVED BY HIS SON, {s['relative']}.",
        f"I FOUND {s['relative']} ON FACEBOOK, IN HIS FIFTIES NOW,",
        "AND SENT HIM A MESSAGE EXPLAINING EVERYTHING.",
        "THEN I WAITED TWO DAYS.",
        f"HIS REPLY: {s['reply']}",
        "HE CALLED ME RIGHT THERE.",
        "I JUST SAT AND LISTENED TO A GROWN MAN CRY OVER A FOLDED PIECE OF PAPER.",
        # -- the years ------------------------------------------------------------
        f"IN {s['death_year']}, HIS DAD DIED OF {s['death_cause_text']}.",
        f"{s['rival_noun']} SOLD",
        "EVERYTHING WITHIN THE MONTH.",
        f"{s['relative']} ALWAYS SUSPECTED HIS FATHER LEFT SOMETHING BEHIND.",
        "BUT THEY NEVER FOUND A WILL.",
        f"THEY EVEN LOST THE HOUSE TO {s['rival_kin']}.",
        "BUT HERE'S THE KICKER.",
        f"{s['years']} YEARS LATER, THE WORKBENCH IS STILL THERE.",
        # -- the reveal ------------------------------------------------------------
        f"THIS MORNING, {s['relative']} DROVE TO THE OLD HOUSE",
        "AND SHOWED THE TENANTS THE PHOTO OF THE NOTE. THEY LET HIM",
        "THEY LET HIM INTO THE GARAGE.",
        "HE REACHED INTO THE HOLLOW LEG OF THE WORKBENCH...",
        "AND FOUND A FALSE BOTTOM.",
        f"INSIDE: {s['treasure_found']}.",
        f"AND {s['treasure2']}.",
        f"THINGS {s['rival']} NEVER KNEW EXISTED.",
        f"{s['relative']} TOLD ME, I'VE FELT CRAZY FOR {s['years']} YEARS,",
        "THINKING MY DAD LEFT US NOTHING.",
        "YOU JUST GAVE ME MY FATHER BACK.",
        "TOMORROW, WE MEET FOR COFFEE.",
        f"I'M GIVING HIM THE BOOK. ALL {pw} OF IT.",
        f"A {pw} BOOK SAT QUIET FOR {s['years']} YEARS,",
        "HOLDING A MESSAGE THAT WAITED FOR THE RIGHT READER.",
    ]


# the 8 global title cards, per spec (main, sub) — timings come from the plan
def cards(s: dict):
    return [
        (f"${s['price']}", None),
        (s["note_date"].replace("TH,", ",").replace("ST,", ",").replace("ND,", ",").replace("RD,", ","), "THE LETTER"),
        ("DO NOT SELL THE HOUSE", "— DAD"),
        ("EX LIBRIS", s["owner"]),
        ("WHO IS THIS?", "THE REPLY"),
        (str(s["death_year"]), s["death_cause_text"]),
        (f"{s['years_num']} YEARS LATER", None),
        (s["place"], s["place_card"]),
    ]
