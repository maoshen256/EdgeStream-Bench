"""Examples in the public guide are part of the data contract."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from edgestream_bench.audit import audit
from edgestream_bench.demo import inputs
from edgestream_bench.report import bundle
from edgestream_bench.schema import InvalidInput, read_events, read_plan

ROOT = Path(__file__).resolve().parents[1]


class ContractTests(unittest.TestCase):
    def test_documented_plan(self):
        doc = (ROOT / "docs/metrics.md").read_text(encoding="utf-8")
        plan, trace = re.findall(r"```jsonl?\n(.*?)\n```", doc, flags=re.S)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "plan.json"
            log = Path(td) / "events.jsonl"
            path.write_bytes(plan.encode())
            log.write_bytes(trace.replace("\n", "\r\n").encode())
            result = audit(read_plan(path), read_events(log))
        total = result["summary"]
        self.assertEqual((total["planned"], total["on_time"], total["late"], total["missing"]),
                         (6, 1, 1, 4))
        self.assertEqual(total["late_combined"], 1)
        self.assertEqual(result["slowest_channels"], [1])

    def test_parser_disallows_bom_and_unknown_plan_properties(self):
        data = inputs("clean")["plan.json"].encode()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "invalid.json"
            for raw in (b"\xef\xbb\xbf" + data, b'{"new":0,' + data[1:],
                        b'{"slots":1,' + data[1:], b'{"period_ns":Infinity}',
                        b" " * 16385):
                path.write_bytes(raw)
                with self.assertRaises(InvalidInput):
                    read_plan(path)

    def test_same_trace_independent_ids(self):
        data = inputs("skew")
        with tempfile.TemporaryDirectory() as td:
            results = []
            for run_id in ("0123456789abcdef", "abcdef0123456789"):
                for name, text in data.items():
                    (Path(td) / name).write_text(text.replace("0000000000000001", run_id),
                                                 encoding="utf-8")
                res = audit(read_plan(Path(td) / "plan.json"), read_events(Path(td) / "events.jsonl"))
                results.append(json.loads(bundle(res)["report.json"]))
            self.assertNotEqual(results[0]["plan"], results[1]["plan"])
            for key in ("summary", "channels", "slowest_channels", "exceptions"):
                self.assertEqual(results[0][key], results[1][key])
