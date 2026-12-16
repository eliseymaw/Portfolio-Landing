"""Find overlapping hours in two cities. No calendar, API key or location access."""
from datetime import datetime, timedelta, timezone
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.agent.capability import MatchingCapability
from src.agent.capability_worker import CapabilityWorker
from src.main import AgentWorker


# Speak the name that the user chose even when two cities share an IANA zone.
# Avoid ambiguous abbreviations such as CST and IST.
PLACES = {
    "London": "Europe/London", "Manchester": "Europe/London",
    "Dublin": "Europe/Dublin", "Lisbon": "Europe/Lisbon",
    "Paris": "Europe/Paris", "Brussels": "Europe/Brussels",
    "Amsterdam": "Europe/Amsterdam", "Berlin": "Europe/Berlin",
    "Munich": "Europe/Berlin", "Zurich": "Europe/Zurich",
    "Rome": "Europe/Rome", "Milan": "Europe/Rome",
    "Barcelona": "Europe/Madrid", "Madrid": "Europe/Madrid",
    "Copenhagen": "Europe/Copenhagen", "Stockholm": "Europe/Stockholm",
    "Oslo": "Europe/Oslo", "Warsaw": "Europe/Warsaw",
    "Helsinki": "Europe/Helsinki", "Vienna": "Europe/Vienna",
    "Prague": "Europe/Prague", "Budapest": "Europe/Budapest",
    "Tallinn": "Europe/Tallinn", "Kyiv": "Europe/Kyiv",
    "Athens": "Europe/Athens", "Istanbul": "Europe/Istanbul",
    "Moscow": "Europe/Moscow", "Saint Petersburg": "Europe/Moscow",
    "Tbilisi": "Asia/Tbilisi", "Yerevan": "Asia/Yerevan",
    "Almaty": "Asia/Almaty", "Baku": "Asia/Baku",
    "Dubai": "Asia/Dubai", "Riyadh": "Asia/Riyadh",
    "Mumbai": "Asia/Kolkata", "Delhi": "Asia/Kolkata",
    "Bengaluru": "Asia/Kolkata", "Chennai": "Asia/Kolkata",
    "Kolkata": "Asia/Kolkata", "Hyderabad": "Asia/Kolkata",
    "Kathmandu": "Asia/Kathmandu", "Karachi": "Asia/Karachi",
    "Dhaka": "Asia/Dhaka", "Bangkok": "Asia/Bangkok",
    "Singapore": "Asia/Singapore", "Jakarta": "Asia/Jakarta",
    "Kuala Lumpur": "Asia/Kuala_Lumpur", "Manila": "Asia/Manila",
    "Hong Kong": "Asia/Hong_Kong", "Taipei": "Asia/Taipei",
    "Shanghai": "Asia/Shanghai", "Beijing": "Asia/Shanghai",
    "Seoul": "Asia/Seoul", "Tokyo": "Asia/Tokyo", "Osaka": "Asia/Tokyo",
    "Perth": "Australia/Perth", "Adelaide": "Australia/Adelaide",
    "Sydney": "Australia/Sydney", "Melbourne": "Australia/Melbourne",
    "Brisbane": "Australia/Brisbane", "Auckland": "Pacific/Auckland",
    "Wellington": "Pacific/Auckland", "Honolulu": "Pacific/Honolulu",
    "Anchorage": "America/Anchorage", "Vancouver": "America/Vancouver",
    "Seattle": "America/Los_Angeles", "San Francisco": "America/Los_Angeles",
    "Los Angeles": "America/Los_Angeles", "San Diego": "America/Los_Angeles",
    "Denver": "America/Denver", "Phoenix": "America/Phoenix",
    "Chicago": "America/Chicago", "Austin": "America/Chicago",
    "Dallas": "America/Chicago", "Houston": "America/Chicago",
    "Detroit": "America/Detroit", "Atlanta": "America/New_York",
    "Washington DC": "America/New_York", "Boston": "America/New_York",
    "New York": "America/New_York", "Miami": "America/New_York",
    "Toronto": "America/Toronto", "Montreal": "America/Toronto",
    "Mexico City": "America/Mexico_City", "Bogota": "America/Bogota",
    "Sao Paulo": "America/Sao_Paulo", "Lima": "America/Lima",
    "Buenos Aires": "America/Argentina/Buenos_Aires", "Santiago": "America/Santiago",
    "Lagos": "Africa/Lagos", "Nairobi": "Africa/Nairobi",
    "Cairo": "Africa/Cairo", "Cape Town": "Africa/Johannesburg",
    "Johannesburg": "Africa/Johannesburg", "Accra": "Africa/Accra",
}
ALIASES = {city.casefold(): city for city in PLACES}
ALIASES.update({
    "new york city": "New York", "nyc": "New York", "n y c": "New York",
    "l a": "Los Angeles", "la": "Los Angeles", "sf": "San Francisco",
    "san fran": "San Francisco", "new delhi": "Delhi", "bangalore": "Bengaluru",
    "são paulo": "Sao Paulo", "montréal": "Montreal", "bogotá": "Bogota",
    "zürich": "Zurich", "washington d c": "Washington DC",
    "st petersburg russia": "Saint Petersburg", "kiev": "Kyiv",
    "london uk": "London", "london england": "London",
})
CITY_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(s) for s in sorted(ALIASES, key=len, reverse=True)) + r")\b"
)
EXIT = {"stop", "done", "cancel", "exit", "quit", "goodbye", "never mind", "never mind thanks"}
UTC = timezone.utc
STEP = timedelta(minutes=15)
SUPPORTED_LENGTHS = (15, 30, 45, 60, 90, 120)
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def normalize(text):
    text = (text or "").casefold()
    text = re.sub(r"\b1[.,]5\s*(?:hours?|hrs?)\b", "90 minutes", text)
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def cities(text):
    """Match complete names; overlap in 'New Delhi' must not create two results."""
    # Do not silently use UK or US time when an explicitly different city was named.
    if re.search(r"\b(?:london (?:in )?(?:ontario|canada)|(?:saint|st) petersburg (?:in )?florida|paris (?:in )?texas)\b", text):
        return []
    matches = list(CITY_PATTERN.finditer(text))
    ordered = []
    for match in matches:
        name = ALIASES[match.group()]
        if name in ordered:
            continue
        if text[:match.start()].endswith("from "):
            ordered.insert(0, name)
        else:
            ordered.append(name)
    return ordered


def requested_duration(text):
    # Keep scheduling preferences separate from the length of the call.
    text = re.sub(r"\b(?:extended|waking|working|business|office) hours\b", "", text)
    text = re.sub(r"\b(?:(?:an|one|1) )?hour and a half\b", "90 minutes", text)
    text = re.sub(r"\bhalf (?:an )?hour\b", "30 minutes", text)
    words = {"fifteen": 15, "thirty": 30, "forty five": 45, "sixty": 60,
             "ninety": 90, "one": 1, "an": 1, "two": 2}
    for word, amount in words.items():
        text = re.sub(r"\b" + word + r" (?=(?:minutes?|mins?|hours?|hrs?)\b)", str(amount) + " ", text)
    match = re.search(r"\b(\d{1,4})\s*(minutes?|mins?|hours?|hrs?)\b", text)
    rest = text if not match else text[:match.start()] + text[match.end():]
    if re.search(r"\b(?:\d+|hours?|hrs?|minutes?|mins?)\b", rest):
        return None
    if not match:
        return 30
    length = int(match.group(1)) * (60 if match.group(2).startswith("h") else 1)
    return length if length in SUPPORTED_LENGTHS else None


def mode_and_days(text, today):
    """Scheduling dates refer to the first city's local day, not the server's."""
    easy = any(word in text for word in ("extended hours", "evenings", "waking hours"))
    modes = [w for w in (*WEEKDAYS, "today", "tomorrow", "next week", "this week")
             if re.search(r"\b" + w + r"\b", text)]
    if len(modes) > 1:
        return None
    date_terms = re.sub(r"\b(?:i am|may i|may we)\b", "", text)
    if re.search(r"\b(?:weekends?|tonight|yesterday|morning|noon|midnight|january|february|march|april|may|june|july|august|september|october|november|december|am|pm)\b", date_terms):
        return None
    mode = modes[0] if modes else ""
    if mode == "tomorrow":
        return today + timedelta(days=1), 1, easy
    if mode == "today":
        return today, 1, easy
    if mode in WEEKDAYS:
        offset = (WEEKDAYS.index(mode) - today.weekday()) % 7
        return today + timedelta(days=offset), 1, easy
    if mode == "next week":
        return today + timedelta(days=7 - today.weekday()), 5, easy
    if mode == "this week":
        return today, 7 - today.weekday(), easy
    return today, 7, easy


def next_overlap(first, second, now, first_day, days, duration=30, extended=False):
    """Return a pair of aware local intervals on a 15-minute grid, or None.

    Iterate in elapsed UTC time so a missing or repeated local hour is never
    counted twice. Match actual weekdays on BOTH sides of the date line.
    """
    if not now.tzinfo or now.utcoffset() is None:
        raise ValueError("An aware timestamp is required")
    if duration not in SUPPORTED_LENGTHS or not 1 <= days <= 7:
        raise ValueError("Unsupported meeting length or search horizon")
    a, b = ZoneInfo(PLACES[first]), ZoneInfo(PLACES[second])
    opening, closing = (8, 20) if extended else (9, 17)
    # Search bounds allow any offset between UTC-12 and UTC+14.
    start = datetime(first_day.year, first_day.month, first_day.day, tzinfo=UTC)
    finish_day = first_day + timedelta(days=days)
    end = start + timedelta(days=days + 1)
    now_utc = now.astimezone(UTC)
    # Leave ten minutes for the callers to get ready.
    earliest = now_utc + timedelta(minutes=10)
    cursor = start - timedelta(days=1)
    if cursor < earliest:
        cursor += ((earliest - cursor) // STEP) * STEP
    count, best = 0, None
    while cursor < end:
        left, right = cursor.astimezone(a), cursor.astimezone(b)
        if best and left.date() > best[0][0]:
            break
        inside = (
            cursor >= earliest
            and first_day <= left.date() < finish_day
            and left.weekday() < 5 and right.weekday() < 5
            and opening <= left.hour < closing
            and opening <= right.hour < closing
        )
        count = count + 1 if inside else 0
        if count >= duration // 15:
            begin = cursor + STEP - timedelta(minutes=duration)
            stop = cursor + STEP
            slots = tuple((begin.astimezone(z), stop.astimezone(z)) for z in (a, b))
            # Prefer the first viable date, then a convenient start on a full
            # or half hour for both cities, then the midpoint of the overlap.
            midpoints = [s.hour * 60 + s.minute + duration / 2 for s, _ in slots]
            rank = (slots[0][0].date(),
                    sum(s.minute % 30 != 0 for s, _ in slots),
                    sum(s.minute != 0 for s, _ in slots),
                    max(abs(m - (opening + closing) * 30) for m in midpoints),
                    begin)
            if not best or rank < best[0]:
                best = (rank, slots)
        cursor += STEP
    return best[1] if best else None


def spoken_time(moment):
    suffix = "AM" if moment.hour < 12 else "PM"
    minutes = f":{moment.minute:02d}" if moment.minute else ""
    return f"{moment.hour % 12 or 12}{minutes} {suffix}"


def spoken_date(moment):
    return f"{moment.strftime('%A, %B')} {moment.day}"


def answer(first, second, text, now):
    length = requested_duration(text)
    if length is None:
        return "Try a call of 15, 30, 45, 60, 90 or 120 minutes."
    horizon = mode_and_days(text, now.astimezone(ZoneInfo(PLACES[first])).date())
    if not horizon:
        return "I can check today, tomorrow, a weekday or next week, using the first city's date."
    day, days, extended = horizon
    match = next_overlap(first, second, now, day, days, length, extended)
    if not match:
        if extended:
            return f"No {length}-minute weekday overlap between 8 AM and 8 PM in {first} and {second} for those dates."
        return (f"No {length}-minute weekday slot fits 9 to 5 in both {first} and {second} for those dates. "
                "To check 8 AM to 8 PM instead, ask again with extended hours.")
    (s1, _), (s2, _) = match
    other = f"{spoken_date(s2)}, " if s1.date() != s2.date() else ""
    hours = "8 AM to 8 PM" if extended else "9 to 5"
    return (f"For a {length}-minute call on {spoken_date(s1)}, try {spoken_time(s1)} in {first}. "
            f"That's {other}{spoken_time(s2)} in {second}, within {hours} in both cities.")


class CallWindowCapability(MatchingCapability):
    worker: AgentWorker = None
    capability_worker: CapabilityWorker = None

    #{{register capability}}

    def call(self, worker: AgentWorker):
        self.worker = worker
        self.capability_worker = CapabilityWorker(self)
        self.worker.session_tasks.create(self.run())

    async def run(self):
        cw = self.capability_worker
        try:
            prompt = ("Which two cities should I compare? "
                      "You can say New York and London next week, or say stop.")
            for attempt in range(2):
                reply = normalize(await cw.run_io_loop(prompt))
                if not reply or reply in EXIT:
                    return
                places = cities(reply)
                if len(places) == 2:
                    await cw.speak(answer(*places, reply, datetime.now(UTC)))
                    return
                if attempt == 0:
                    prompt = "Please repeat two city names, like Tokyo and Sydney, or say stop."
            await cw.speak("I couldn't match exactly two supported cities. Let's try another time.")
        except ZoneInfoNotFoundError:
            await cw.speak("Time zone data is missing here, so I can't suggest a reliable time.")
        except Exception as exc:
            self.worker.editor_logging_handler.error(f"Could not compare cities ({type(exc).__name__})")
            await cw.speak("I couldn't compare the time zones just now.")
        finally:
            cw.resume_normal_flow()
