TITLE = "Parse dates in mixed formats"
ABOUT = "Dates typed by people and systems. Day comes first when a date is ambiguous. Nonsense must be refused, not guessed."
REQUIRE = ['date|timestamp', 'pars|read|understand|natural|human|mixed|recogni|different formats|free.?form|from (text|string)|string to']  # a request must match every one
NOT = ['xlsx', 'excel', 'spreadsheet', 'workbook', r'format (a|an|the|as|to)\b', 'generate', 'picker', 'calendar', 'recurring', 'cron', 'schedule', 'holiday']  # other jobs that share these words
CONTRACT = "solve(text: str) -> datetime (or None / an exception when it is not a date)"
from datetime import datetime
def at(want):
    def check(got):
        try: g = datetime.fromisoformat(got) if isinstance(got, str) else None
        except ValueError: g = None
        if g is None: return f"got {got!r}"
        w = datetime.fromisoformat(want)
        if w.tzinfo: return None if g.tzinfo and g == w else f"got {got}"
        return None if g.replace(tzinfo=None) == w else f"got {got}"
    return check
def refuse(got): return None if got is None else f"guessed {got}"
CASES = [
 dict(id="iso-z", why="ISO timestamp in UTC", input="2026-12-22T10:05:00Z", check=at("2026-12-22T10:05:00+00:00")),
 dict(id="iso-offset", why="ISO with a +05:30 offset kept", input="2026-12-22T10:05:00+05:30", check=at("2026-12-22T10:05:00+05:30")),
 dict(id="iso-date", why="Plain ISO date is not flipped by day-first", input="2026-03-04", check=at("2026-03-04")),
 dict(id="email-header", why="Email header date (RFC 2822)", input="Tue, 22 Dec 2026 10:05:00 +0000", check=at("2026-12-22T10:05:00+00:00")),
 dict(id="us-long", why="Month name with a 12-hour time", input="Dec 22, 2026 10:05 PM", check=at("2026-12-22T22:05:00")),
 dict(id="day-first", why="03/04/2026 is 3 April when day comes first", input="03/04/2026", check=at("2026-04-03")),
 dict(id="ordinal", why="22nd December 2026", input="22nd December 2026", check=at("2026-12-22")),
 dict(id="french", why="A French date", input="22 décembre 2026", check=at("2026-12-22")),
 dict(id="hindi", why="A Hindi date", input="22 दिसंबर 2026", check=at("2026-12-22")),
 dict(id="unix", why="A Unix timestamp in seconds", input="1797933900", check=at("2026-12-22T10:05:00+00:00")),
 dict(id="feb-30", why="30 February is refused", input="2026-02-30", check=refuse, may_raise=True),
 dict(id="garbage", why="Text that is not a date is refused", input="ship the parser", check=refuse, may_raise=True),
 dict(id="version", why="A version number is not a date", input="v3.11.2", check=refuse, may_raise=True),
]
