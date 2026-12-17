"""Deterministic synthetic timing traces. No wall clock, video, model or network."""

from dataclasses import asdict

from .report import encode
from .schema import Plan

CASES = {"skew": "0000000000000001", "gaps": "0000000000000002", "clean": "0000000000000003"}


def synthetic(case="skew"):
    plan = Plan(1, CASES[case], 4, 10, 1_000_000_000, 200_000_000, True)
    events = []
    for slot in range(plan.slots):
        for channel in range(plan.channels):
            record = dict(run_id=plan.run_id, channel=channel, slot=slot)
            if case == "gaps":
                if channel == 2 or (channel == 1 and slot in (0, 3, 4, 8, 9)):
                    continue
                if channel == 1 and slot in (2, 5):
                    events.append(dict(record, status="dropped" if slot == 2 else "error"))
                    continue
            start = plan.due(channel, slot) + 5_000_000
            work = 10_000_000
            if case == "skew" and channel == 3 and slot < 8:
                # Still finishes inside the one-second period, after its 200 ms deadline.
                start = plan.due(channel, slot) + 220_000_000
            if case == "gaps" and channel == 0 and slot == 1:
                work = 210_000_000
            events.append(dict(record, status="done", start_ns=start, finish_ns=start + work))
    return plan, events


def inputs(case):
    plan, events = synthetic(case)
    return {"plan.json": encode(asdict(plan)),
            "events.jsonl": "".join(encode(event, compact=True) for event in events)}
