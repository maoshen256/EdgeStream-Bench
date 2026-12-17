"""Checks for the published examples and a complete loss of one planned stream."""
import hashlib
import unittest

from edgestream_bench.audit import audit
from edgestream_bench.demo import inputs, synthetic
from edgestream_bench.report import bundle
from edgestream_bench.schema import InvalidInput
from tests.verify_install import EXPECTED


class ReleaseExamples(unittest.TestCase):
    def test_fixture_bytes(self):
        h = hashlib.sha256()
        for case in ("clean", "gaps", "skew"):
            files = {**inputs(case), **bundle(audit(*synthetic(case)))}
            for name, content in sorted(files.items()):
                h.update(f"{hashlib.sha256(content.encode()).hexdigest()}  {case}/{name}\n".encode())
        self.assertEqual(h.hexdigest(), EXPECTED)

    def test_one_silent_stream_everything_else_clean(self):
        p, events = synthetic("clean")
        for silent in range(p.channels):
            data = audit(p, (e for e in events if e["channel"] != silent))
            self.assertEqual(data["slowest_channels"], [silent])
            self.assertEqual(data["summary"]["on_time_rate"], 0.75)
            self.assertEqual(data["exceptions"], [
                dict(channel=silent, first_slot=0, last_slot=9, reason="no_record")])

    def test_one_ns_late_final_sample(self):
        p, events = synthetic("clean")
        events[-1]["finish_ns"] = p.due(3, 9) + p.deadline_ns + 1
        result = audit(p, events)
        self.assertEqual(result["summary"]["late_combined"], 1)
        self.assertEqual(result["channels"][3]["longest_failed"], 1)
        self.assertEqual(result["summary"]["missing"], 0)

    def test_conflicting_terminal_states_rejected(self):
        p, events = synthetic()
        events.append(dict(run_id=p.run_id, channel=0, slot=0, status="error"))
        with self.assertRaises(InvalidInput):
            audit(p, events)

    def test_event_from_another_run(self):
        p, _ = synthetic("clean")
        _, events = synthetic("skew")
        with self.assertRaises(InvalidInput):
            audit(p, events)
