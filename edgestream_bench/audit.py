"""Pure deadline audit. The denominator comes only from the independent plan."""

from __future__ import annotations

from dataclasses import asdict
from typing import Iterable

from . import __version__
from .schema import InvalidInput, Plan, validate


def percentile_ms(ordered: list[int], q: int) -> float | None:
    """Linear percentile on sorted nanoseconds, with exact integer rank math."""
    if not ordered:
        return None
    left, fraction = divmod((len(ordered) - 1) * q, 100)
    right = left + 1 if fraction else left
    return (ordered[left] * (100 - fraction) + ordered[right] * fraction) / 100_000_000


def _stats(channel, plan, planned, latencies, waits, work, dropped, errors,
           late_start, late_work, late_combined, longest_missing, longest_failed):
    latencies.sort()
    completed = len(latencies)
    late = late_start + late_work + late_combined
    missing = planned - completed
    on_time = completed - late
    return {
        "channel": channel,
        "planned": planned, "completed": completed, "on_time": on_time,
        "late": late, "missing": missing, "no_record": missing - dropped - errors,
        "dropped": dropped, "errors": errors,
        "late_start": late_start, "late_work": late_work, "late_combined": late_combined,
        "on_time_rate": on_time / planned,
        "completed_fps": completed * 1_000_000_000 / plan.duration_ns,
        "effective_fps": on_time * 1_000_000_000 / plan.duration_ns,
        "longest_missing": longest_missing, "longest_failed": longest_failed,
        "p50_ms": percentile_ms(latencies, 50),
        "p95_ms": percentile_ms(latencies, 95),
        "p99_ms": percentile_ms(latencies, 99),
        "max_ms": latencies[-1] / 1_000_000 if latencies else None,
        "start_lag_p95_ms": percentile_ms(sorted(waits), 95),
        "service_p95_ms": percentile_ms(sorted(work), 95),
        "passed": on_time == planned,
    }


def _lane(plan, channel, events, exceptions, pooled):
    # Compute holes from successive actual keys. Even a long, entirely silent
    # channel needs only one interval and no synthetic per-slot allocations.
    previous_done = previous_ok = previous_key = -1
    longest_missing = longest_failed = 0
    latencies, waits, work = [], [], []
    dropped = errors = late_start = late_work = combined = 0

    def note(first, last, reason):
        if first > last:
            return
        if exceptions and exceptions[-1]["channel"] == channel:
            prior = exceptions[-1]
            if prior["reason"] == reason and prior["last_slot"] + 1 == first:
                prior["last_slot"] = last
                return
        exceptions.append({"channel": channel, "first_slot": first,
                           "last_slot": last, "reason": reason})

    for slot in sorted(events):
        note(previous_key + 1, slot - 1, "no_record")
        previous_key = slot
        event = events[slot]
        if event["status"] != "done":
            dropped += int(event["status"] == "dropped")
            errors += int(event["status"] == "error")
            note(slot, slot, event["status"])
            continue

        longest_missing = max(longest_missing, slot - previous_done - 1)
        previous_done = slot
        lag = event["start_ns"] - plan.due(channel, slot)
        service = event["finish_ns"] - event["start_ns"]
        latency = lag + service
        latencies.append(latency)
        waits.append(lag)
        work.append(service)
        if latency <= plan.deadline_ns:
            longest_failed = max(longest_failed, slot - previous_ok - 1)
            previous_ok = slot
        elif lag > plan.deadline_ns:
            late_start += 1
            note(slot, slot, "late_start")
        elif service > plan.deadline_ns:
            late_work += 1
            note(slot, slot, "late_work")
        else:
            combined += 1
            note(slot, slot, "late_combined")

    note(previous_key + 1, plan.slots - 1, "no_record")
    longest_missing = max(longest_missing, plan.slots - previous_done - 1)
    longest_failed = max(longest_failed, plan.slots - previous_ok - 1)
    for dest, source in zip(pooled, (latencies, waits, work)):
        dest.extend(source)
    return _stats(channel, plan, plan.slots, latencies, waits, work, dropped,
                  errors, late_start, late_work, combined, longest_missing, longest_failed)


def audit(plan: Plan, events: Iterable[dict]) -> dict:
    """Return a stable, JSON-safe result without mutating input or doing I/O."""
    index = [{} for _ in range(plan.channels)]
    for line, event in enumerate(events, start=1):
        try:
            channel, slot = validate(plan, event)
            if slot in index[channel]:
                raise InvalidInput("duplicate channel and slot")
        except InvalidInput as exc:
            raise InvalidInput(f"event {line}: {exc}") from exc
        index[channel][slot] = event.copy()

    pooled = ([], [], [])
    exceptions = []
    lanes = [_lane(plan, i, records, exceptions, pooled)
             for i, records in enumerate(index)]
    counters = ("dropped", "errors", "late_start", "late_work", "late_combined")
    totals = _stats("ALL", plan, plan.slots * plan.channels, *pooled,
                    *(sum(lane[k] for lane in lanes) for k in counters),
                    max(lane["longest_missing"] for lane in lanes),
                    max(lane["longest_failed"] for lane in lanes))
    fewest = min(lane["on_time"] for lane in lanes)
    return {
        "tool_version": __version__, "plan": asdict(plan),
        "summary": totals, "channels": lanes,
        "slowest_channels": [x["channel"] for x in lanes if x["on_time"] == fewest],
        "exceptions": exceptions,
    }
