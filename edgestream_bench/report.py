"""Stable output formats. No timestamps, host names, raw input or OS-specific paths."""

from __future__ import annotations

import csv
import io
import json


def encode(obj, *, compact=False):
    options = {"separators": (",", ":")} if compact else {"indent": 2}
    return json.dumps(obj, sort_keys=True, allow_nan=False, **options) + "\n"


def _csv(rows, names):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=names, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def csv_summary(result):
    rows = [result["summary"], *result["channels"]]
    slowest = set(result["slowest_channels"])
    items = [{"run_id": result["plan"]["run_id"], **row,
              "slowest": row["channel"] in slowest} for row in rows]
    return _csv(items, items[0].keys())


def csv_exceptions(result):
    return _csv(result["exceptions"], ("channel", "first_slot", "last_slot", "reason"))


def _ms(number):
    return "-" if number is None else f"{number:.6f}".rstrip("0").rstrip(".")


def readable(result):
    plan = result["plan"]
    total = result["summary"]
    verdict = "PASS" if total["passed"] else "FAIL"
    worst = ", ".join(map(str, result["slowest_channels"]))
    lines = [
        f"EdgeStream-Bench {result['tool_version']} | {verdict} | run {plan['run_id']}",
        f"{plan['channels']} channels x {plan['slots']} slots | "
        f"period {plan['period_ns']} ns | budget {plan['deadline_ns']} ns",
        f"On time: {total['on_time']}/{total['planned']} ({total['on_time_rate']:.2%})"
        f" | completed: {total['completed']} | late: {total['late']} | missing: {total['missing']}",
        f"Completed / effective FPS (sum): {total['completed_fps']:.3f} / "
        f"{total['effective_fps']:.3f} | slowest channel(s): {worst}",
        "",
        " ch     done   on-time  late  miss   on-time%  eff.fps  gap  fail-run   P50/P95/P99 ms",
    ]
    for r in result["channels"]:
        quantiles = "/".join(_ms(r[key]) for key in ("p50_ms", "p95_ms", "p99_ms"))
        lines.append(
            f"{r['channel']:>3} {r['completed']:>8} {r['on_time']:>9} "
            f"{r['late']:>5} {r['missing']:>5} {r['on_time_rate']:>10.2%} "
            f"{r['effective_fps']:>8.3f} {r['longest_missing']:>4} "
            f"{r['longest_failed']:>9}   {quantiles}"
        )
    lines += [
        "",
        "gap = longest missing run, fail-run = longest late or missing run (slots).",
        f"Missing: no record {total['no_record']}, dropped {total['dropped']}, errors {total['errors']}.",
        f"Late: already late at start {total['late_start']}, service over budget "
        f"{total['late_work']}, combined delay {total['late_combined']}.",
        "Timing categories alone do not establish root cause.",
    ]
    if result["exceptions"]:
        lines.append("Exceptions (channel, inclusive slots, reason):")
        for e in result["exceptions"][:12]:
            lines.append(f"  {e['channel']}  {e['first_slot']}..{e['last_slot']}  {e['reason']}")
        if len(result["exceptions"]) > 12:
            lines.append("  ... see JSON or exceptions.csv for the full list.")
    return "\n".join(lines) + "\n"


FORMATS = {"text": readable, "json": encode, "csv": csv_summary}


def bundle(result):
    return {"report.json": encode(result), "summary.csv": csv_summary(result),
            "exceptions.csv": csv_exceptions(result), "report.txt": readable(result)}
