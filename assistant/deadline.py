"""The 'beyond Q&A' idea: proactive access-deadline awareness (guide §5).

Why this one: 'when does my access end / can I still extend?' is the one question where
a language model is most likely to get the date arithmetic wrong, and the cost of a miss
is the highest (§5: extensions cannot be granted after access has ended). So it is plain
date arithmetic in code, not model output, and it speaks up unprompted when time is short.
"""
from datetime import date, timedelta

ACCESS_WEEKS = 12      # §5
EXTENSION_WEEKS = 4    # §5, one extension only
NUDGE_DAYS = 14        # our product choice, not from the guide


def parse_date(value) -> date:
    """Strict YYYY-MM-DD, a sane range, not in the future. Anything else is a ValueError."""
    if not isinstance(value, str):
        raise ValueError("date must be a string")
    d = date.fromisoformat(value)
    if not 2000 <= d.year <= 2100 or d > date.today():
        raise ValueError("date out of range (cannot enrol in the future)")
    return d


def access_status(enrolled: date, today: date | None = None, extension_used: bool = False) -> dict:
    today = today or date.today()
    base_end = enrolled + timedelta(weeks=ACCESS_WEEKS)
    end = base_end + timedelta(weeks=EXTENSION_WEEKS) if extension_used else base_end
    days_left = (end - today).days
    can_extend = (not extension_used) and today <= base_end
    return {"access_ends": end, "days_left": days_left, "can_extend": can_extend,
            "extension_used": extension_used, "ended": days_left < 0}


def message(enrolled: date, today: date | None = None, extension_used: bool = False) -> str:
    s = access_status(enrolled, today, extension_used)
    end = s["access_ends"].strftime("%d %b %Y")
    if s["ended"]:
        return (f"Your access ended on {end}. Extensions cannot be granted after access has ended (§5).")
    line = f"Your access ends on {end} ({s['days_left']} days left) (§5)."
    if s["days_left"] == 0 and not extension_used:
        return ("Today is your last day of access (§5). You can still request your one 4-week extension through the "
                "Help button, but only today, so do it now (§5).")
    if extension_used:
        return line + " You have already used your one extension, so no further extension is possible (§5)."
    if s["can_extend"] and s["days_left"] <= NUDGE_DAYS:
        line += (" Heads up: you can request one 4-week extension through the Help button on the "
                 "course page, but only before your access ends (§5).")
    elif s["can_extend"]:
        line += " You can request one 4-week extension through the Help button before then (§5)."
    return line


def timeline(enrolled: date, today: date | None = None, extension_used: bool = False) -> dict:
    """Everything the UI needs to draw the access bar. Dates are ISO strings."""
    today = today or date.today()
    st = access_status(enrolled, today, extension_used)
    base_end = enrolled + timedelta(weeks=ACCESS_WEEKS)
    return {"enrolled": enrolled.isoformat(), "today": today.isoformat(),
            "extension_used": extension_used,
            "access_ends": st["access_ends"].isoformat(),
            "extension_ends": (base_end + timedelta(weeks=EXTENSION_WEEKS)).isoformat(),
            "days_left": st["days_left"], "can_extend": st["can_extend"], "ended": st["ended"],
            "nudge": st["can_extend"] and st["days_left"] <= NUDGE_DAYS,
            "message": message(enrolled, today, extension_used)}
