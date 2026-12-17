import itertools
import random
import unittest
from dataclasses import replace

from edgestream_bench.audit import audit
from edgestream_bench.demo import synthetic
from edgestream_bench.schema import InvalidInput, MAX_NS, Plan


def plan(**kwargs):
    return replace(Plan(1, "abcde01234567890", 1, 5, 100, 20, False), **kwargs)


def done(p, slot, delay=0, duration=1, channel=0):
    start = p.due(channel, slot) + delay
    return dict(run_id=p.run_id, channel=channel, slot=slot, status="done",
                start_ns=start, finish_ns=start + duration)


class MetricTests(unittest.TestCase):
    def test_all_completed_but_starved_channel(self):
        p, events = synthetic()
        result = audit(p, events)
        self.assertLess(max(e["finish_ns"] for e in events), p.duration_ns)
        self.assertEqual(result["slowest_channels"], [3])
        r = result["summary"]
        self.assertEqual((r["planned"], r["completed"], r["on_time"]), (40, 40, 32))
        self.assertEqual((r["completed_fps"], r["effective_fps"]), (4, 3.2))
        self.assertFalse(r["passed"])
        self.assertEqual(result["channels"][3]["effective_fps"], .2)
        self.assertEqual(r["longest_missing"], 0)
        self.assertEqual(r["longest_failed"], 8)
        self.assertEqual(result["exceptions"], [
            dict(channel=3, first_slot=0, last_slot=7, reason="late_start")])

    def test_silent_lane_and_tails(self):
        r = audit(*synthetic("gaps"))
        self.assertEqual(r["slowest_channels"], [2])
        total = r["summary"]
        self.assertEqual([total[x] for x in ("missing", "no_record", "dropped", "errors")],
                         [17, 15, 1, 1])
        self.assertEqual(r["channels"][1]["longest_missing"], 4)
        self.assertEqual(r["channels"][2]["longest_missing"], 10)
        self.assertIsNone(r["channels"][2]["p95_ms"])
        self.assertIn(dict(channel=1, first_slot=8, last_slot=9, reason="no_record"),
                      r["exceptions"])

    def test_complete_and_ties(self):
        r = audit(*synthetic("clean"))
        self.assertTrue(r["summary"]["passed"])
        self.assertEqual(r["slowest_channels"], [0, 1, 2, 3])
        self.assertEqual(r["exceptions"], [])

    def test_stagger_floor_and_aligned(self):
        p = plan(channels=3, stagger=True)
        self.assertEqual([p.due(c, 2) for c in range(3)], [200, 233, 266])
        self.assertEqual(replace(p, stagger=False).due(2, 2), 200)

    def test_budget_boundary_and_lateness_split(self):
        p = plan()
        rows = [done(p, 0, 0, 20), done(p, 1, 0, 21), done(p, 2, 20, 1),
                done(p, 3, 21, 22), done(p, 4, 20, 0)]
        r = audit(p, rows)["summary"]
        self.assertEqual((r["on_time"], r["late"], r["missing"]), (2, 3, 0))
        self.assertEqual((r["late_start"], r["late_work"], r["late_combined"]), (1, 1, 1))
        self.assertEqual(r["longest_failed"], 3)

    def test_integer_comparison_above_float_resolution(self):
        limit = 2**53
        p = plan(slots=1, period_ns=limit + 2, deadline_ns=limit)
        self.assertFalse(audit(p, [done(p, 0, 0, limit + 1)])["summary"]["passed"])

    def test_pool_latency_not_mean_of_lane_percentiles(self):
        p = plan(channels=2, slots=3, period_ns=1_000_000_000)
        events = [done(p, s, 0, t * 1_000_000) for s, t in enumerate((0, 10, 20))]
        events.append(done(p, 0, 0, 100_000_000, 1))
        r = audit(p, reversed(events))
        x = r["summary"]
        self.assertEqual((x["p50_ms"], x["p95_ms"], x["p99_ms"]), (15, 88, 97.6))
        self.assertEqual(r["channels"][1]["p99_ms"], 100)
        self.assertEqual(x["service_p95_ms"], 88)
        self.assertEqual(x["start_lag_p95_ms"], 0)

    def test_empty_trace_is_a_valid_failure(self):
        r = audit(plan(slots=10**9), [])
        self.assertEqual(r["summary"]["longest_missing"], 10**9)
        self.assertEqual(r["summary"]["on_time_rate"], 0)
        self.assertEqual(len(r["exceptions"]), 1)
        self.assertIsNone(r["summary"]["max_ms"])

    def test_combined_gap_with_late_result(self):
        p = plan()
        row = audit(p, [done(p, 2, 50)])["summary"]
        self.assertEqual((row["longest_missing"], row["longest_failed"]), (2, 5))

    def test_input_unchanged_and_order_independent(self):
        p, events = synthetic("gaps")
        before = [dict(e) for e in events]
        self.assertEqual(audit(p, events), audit(p, reversed(events)))
        self.assertEqual(events, before)

    def test_reference_for_random_plans(self):
        # Independent dense oracle includes missing prefix, suffix and whole lanes.
        rng = random.Random(44017)
        for _ in range(120):
            p = plan(channels=rng.randrange(1, 6), slots=rng.randrange(1, 30))
            events, expected = [], []
            for c in range(p.channels):
                states = rng.choices(("none", "done", "late", "dropped", "error"), k=p.slots)
                expected.append(states)
                for slot, status in enumerate(states):
                    if status == "none":
                        continue
                    if status in ("late", "done"):
                        events.append(done(p, slot, 30 if status == "late" else 0, 1, c))
                    else:
                        events.append(dict(run_id=p.run_id, channel=c, slot=slot, status=status))
            rng.shuffle(events)
            result = audit(p, events)
            summary = result["summary"]
            self.assertEqual(summary["on_time"] + summary["late"] + summary["missing"],
                             p.channels * p.slots)
            for c, states in enumerate(expected):
                stats = result["channels"][c]
                self.assertEqual(stats["on_time"], states.count("done"))
                self.assertEqual(stats["late"], states.count("late"))
                for field, allowed in (("longest_missing", {"done", "late"}),
                                       ("longest_failed", {"done"})):
                    groups = itertools.groupby(state not in allowed for state in states)
                    longest = max((sum(group) for flag, group in groups if flag), default=0)
                    self.assertEqual(stats[field], longest)
                failures = [s for e in result["exceptions"] if e["channel"] == c
                            for s in range(e["first_slot"], e["last_slot"] + 1)]
                self.assertEqual(failures, [i for i, state in enumerate(states) if state != "done"])
            if events:
                newer = audit(p, events[1:])["summary"]
                self.assertLessEqual(newer["on_time"], summary["on_time"])


class ValidationTests(unittest.TestCase):
    def test_plan_bounds(self):
        for params in (dict(channels=True), dict(slots=0), dict(period_ns=-1),
                       dict(deadline_ns=0), dict(stagger=0), dict(run_id="url"),
                       dict(schema_version=2), dict(period_ns=MAX_NS),
                       dict(channels=4097), dict(slots=10**9+1), dict(slots=1.0)):
            with self.subTest(params=params), self.assertRaises(InvalidInput):
                plan(**params)

    def test_event_bounds_and_status(self):
        p = plan()
        for changes in (dict(start_ns=99), dict(finish_ns=99), dict(channel=True),
                        dict(channel=-1), dict(channel=1), dict(slot=5), dict(slot=1.0),
                        dict(slot=-1), dict(run_id="123"), dict(status="unknown"),
                        dict(status="error"), dict(status="dropped"), dict(status=[]),
                        dict(finish_ns=MAX_NS+1), dict(extra="unexpected")):
            with self.subTest(changes=changes), self.assertRaises(InvalidInput):
                audit(p, [dict(done(p, 1), **changes)])

    def test_missing_fields_and_duplicates(self):
        p = plan()
        full = done(p, 0)
        for field in full:
            with self.subTest(field=field), self.assertRaises(InvalidInput):
                audit(p, [{k: v for k, v in full.items() if k != field}])
        with self.assertRaisesRegex(InvalidInput, "event 2: duplicate"):
            audit(p, [full, full])
