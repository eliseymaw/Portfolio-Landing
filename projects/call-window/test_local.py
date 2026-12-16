"""Synthetic tests only. A stubbed device cannot replace the OpenHome Live Editor."""
import asyncio
from datetime import datetime, date, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo


class Speaker:
    def __init__(self, replies, fail=False):
        self.replies, self.fail = iter(replies), fail
        self.played = []
        self.resumed = 0

    async def speak(self, statement):
        self.played.append(statement)

    async def run_io_loop(self, prompt):
        if self.fail:
            raise TimeoutError("simulated device timeout")
        return next(self.replies)

    def resume_normal_flow(self):
        self.resumed += 1


def load_ability():
    stubs = {name: types.ModuleType(name) for name in (
        "src", "src.main", "src.agent", "src.agent.capability", "src.agent.capability_worker")}
    stubs["src.main"].AgentWorker = object
    stubs["src.agent.capability"].MatchingCapability = object
    stubs["src.agent.capability_worker"].CapabilityWorker = lambda app: app.worker.speaker
    spec = spec_from_file_location("call_window", Path(__file__).parent / "call-window" / "main.py")
    mod = module_from_spec(spec)
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


cw = load_ability()
UTC = timezone.utc


class TimeTest(unittest.TestCase):
    def day(self, first, second, day, minutes=30, extended=False):
        asof = datetime.fromisoformat(day).replace(tzinfo=UTC) - timedelta(days=2)
        return cw.next_overlap(first, second, asof, date.fromisoformat(day), 1, minutes, extended)

    def test_timezone_names_are_available(self):
        for name in set(cw.PLACES.values()):
            self.assertTrue(ZoneInfo(name))

    def test_dst_noncoincident(self):
        for day, expected in (("2027-03-12", 5), ("2027-03-15", 4), ("2027-03-29", 5)):
            (a, _), (b, _) = self.day("New York", "London", day)
            self.assertEqual(b.hour - a.hour, expected)
            self.assertEqual(a.astimezone(UTC), b.astimezone(UTC))

    def test_dead_zone_changes_with_dst(self):
        self.assertIsNone(self.day("Los Angeles", "London", "2027-03-12"))
        self.assertIsNotNone(self.day("Los Angeles", "London", "2027-03-15"))
        self.assertIsNone(self.day("Los Angeles", "London", "2027-03-29"))

    def test_quarter_hour(self):
        (a, _), (b, _) = self.day("Kathmandu", "Delhi", "2026-12-16")
        self.assertEqual(a.hour * 60 + a.minute - b.hour * 60 - b.minute, 15)

    def test_date_line(self):
        (a, _), (b, _) = self.day("Honolulu", "Auckland", "2026-12-16")
        self.assertEqual(a.date() + timedelta(days=1), b.date())
        self.assertIsNone(self.day("Honolulu", "Auckland", "2026-12-18"))

    def test_weekend(self):
        self.assertIsNone(self.day("Moscow", "Tokyo", "2026-12-19", extended=True))

    def test_extended_window(self):
        self.assertIsNone(self.day("London", "Tokyo", "2026-12-16"))
        self.assertIsNotNone(self.day("London", "Tokyo", "2026-12-16", extended=True))

    def test_elapsed_time(self):
        now = datetime(2026, 12, 16, 16, 21, tzinfo=UTC)
        self.assertIsNone(cw.next_overlap("London", "Dublin", now, now.date(), 1))
        now -= timedelta(minutes=1)
        chosen = cw.next_overlap("London", "Dublin", now, now.date(), 1)
        self.assertEqual(chosen[0][0].minute, 30)
        self.assertEqual(chosen[0][1].hour, 17)
        self.assertEqual(chosen[0][1].minute, 0)

    def test_overlapping_names(self):
        self.assertEqual(cw.cities(cw.normalize("New York City and New Delhi")), ["New York", "Delhi"])
        self.assertEqual(cw.cities(cw.normalize("When can I call London from New York next week?")),
                         ["New York", "London"])
        self.assertEqual(cw.cities(cw.normalize("Paris Texas and Austin")), [])

    def test_parser(self):
        self.assertEqual(cw.requested_duration("ninety minutes"), 90)
        self.assertEqual(cw.requested_duration("half an hour"), 30)
        self.assertEqual(cw.requested_duration("1 hour"), 60)
        self.assertIsNone(cw.requested_duration("70 minutes"))
        self.assertEqual(cw.mode_and_days("next week", date(2026, 12, 16)),
                         (date(2026, 12, 21), 5, False))

    def test_dates_from_origin(self):
        today = datetime(2026, 12, 16, 17, tzinfo=UTC)
        self.assertIn("December 18", cw.answer("Tokyo", "Seoul", "tomorrow", today))

    def test_extended_hours_with_no_length(self):
        now = datetime(2026, 12, 16, 1, tzinfo=UTC)
        for phrase in ("I am in London, may I call Tokyo today with extended hours?",
                       "London and Tokyo waking hours today"):
            result = cw.answer("London", "Tokyo", cw.normalize(phrase), now)
            self.assertIn("30-minute call", result)
            self.assertIn("8 AM to 8 PM", result)
        self.assertIn("No 30-minute", cw.answer("London", "Tokyo", "working hours today", now))

    def test_conversational_length(self):
        for phrase in ("1.5 hours", "an hour and a half", "ninety minutes"):
            self.assertEqual(cw.requested_duration(cw.normalize(phrase)), 90)
        for phrase in ("30 or 60 minutes", "15 minutes and 30 minutes", "2.5 hours"):
            self.assertIsNone(cw.requested_duration(cw.normalize(phrase)))
        self.assertIsNone(cw.mode_and_days("at noon today", date(2026, 12, 16)))

    def test_aware_only(self):
        with self.assertRaises(ValueError):
            cw.next_overlap("Oslo", "Berlin", datetime(2026, 12, 15), date(2026, 12, 16), 1)

    def test_property_examples(self):
        # Exercise varied IANA offsets over both sides of daylight-saving changes.
        names = sorted(cw.PLACES)
        for day in ("2027-03-15", "2027-03-29", "2027-10-25", "2027-11-08"):
            for i, first in enumerate(names):
                second = names[(i + 19) % len(names)]
                for extended in (False, True):
                    length = cw.SUPPORTED_LENGTHS[i % len(cw.SUPPORTED_LENGTHS)]
                    pair = self.day(first, second, day, length, extended)
                    if pair is None:
                        continue
                    self.assertEqual(pair[0][0].date().isoformat(), day)
                    self.assertEqual(pair[0][0].astimezone(UTC), pair[1][0].astimezone(UTC))
                    for s, e in pair:
                        self.assertLess(s.weekday(), 5)
                        self.assertGreaterEqual(s.hour, 8 if extended else 9)
                        self.assertLessEqual(e.hour * 60 + e.minute, (20 if extended else 17) * 60)
                        self.assertEqual(e.astimezone(UTC) - s.astimezone(UTC), timedelta(minutes=length))


class InteractionTest(unittest.IsolatedAsyncioTestCase):
    async def run_voice(self, data, fail=False):
        tasks = []
        log = []
        worker = types.SimpleNamespace(
            editor_logging_handler=types.SimpleNamespace(error=log.append),
            session_tasks=types.SimpleNamespace(create=tasks.append),
            speaker=Speaker(data, fail),
        )
        cw.CallWindowCapability().call(worker)
        self.assertEqual(len(tasks), 1)
        await tasks[0]
        self.assertEqual(worker.speaker.resumed, 1)
        self.assertEqual(bool(log), fail)
        return worker.speaker.played

    async def test_complete(self):
        sentence, = await self.run_voice(["New York and London next week"])
        self.assertIn("New York", sentence)
        self.assertIn("London", sentence)

    async def test_extended_voice(self):
        sentence, = await self.run_voice(["London and Tokyo next week, extended hours"])
        self.assertIn("30-minute call", sentence)
        self.assertIn("8 AM to 8 PM", sentence)

    async def test_no_speech(self):
        self.assertEqual(await self.run_voice([""]), [])

    async def test_exit(self):
        self.assertEqual(await self.run_voice(["STOP!"]), [])
        self.assertEqual(await self.run_voice(["Lima", "cancel"]), [])

    async def test_request_again(self):
        line, = await self.run_voice(["one city", "New York and London"])
        self.assertIn("London", line)

    async def test_too_many_cities(self):
        line, = await self.run_voice(["Paris Berlin Milan", "Milan Kyiv Rome"])
        self.assertIn("two supported cities", line)

    async def test_device_timeout(self):
        line, = await self.run_voice([], True)
        self.assertIn("couldn't compare", line)


if __name__ == "__main__":
    unittest.main(verbosity=2)
