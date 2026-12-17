"""Version 1 wire format. Reject unrecognized fields and never echo input values."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Iterator

MAX_NS = (1 << 63) - 1
MAX_BYTES = 16_384


class InvalidInput(ValueError):
    """A plan or trace cannot be interpreted unambiguously."""


def _integer(obj: dict, key: str, low: int, high: int) -> int:
    value = obj[key]
    if type(value) is not int or not low <= value <= high:
        raise InvalidInput(f"{key} must be an integer in [{low}, {high}]")
    return value


def _object(pairs: list) -> dict:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InvalidInput("duplicate JSON property")
        obj[key] = value
    return obj


def _bad_number(_token: str):
    raise InvalidInput("non-finite number")


def _load(data: bytes) -> dict:
    if len(data) > MAX_BYTES:
        raise InvalidInput("record exceeds 16384 bytes")
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                         parse_constant=_bad_number)
    except InvalidInput:
        raise
    except (ValueError, RecursionError) as exc:
        raise InvalidInput("invalid UTF-8 or JSON") from exc
    if type(obj) is not dict:
        raise InvalidInput("expected a JSON object")
    return obj


@dataclass(frozen=True, slots=True)
class Plan:
    schema_version: int
    run_id: str
    channels: int
    slots: int
    period_ns: int
    deadline_ns: int
    stagger: bool

    def __post_init__(self):
        obj = {f.name: getattr(self, f.name) for f in fields(self)}
        _integer(obj, "schema_version", 1, 1)
        _integer(obj, "channels", 1, 4096)
        _integer(obj, "slots", 1, 1_000_000_000)
        _integer(obj, "period_ns", 1, MAX_NS)
        _integer(obj, "deadline_ns", 1, MAX_NS)
        if type(self.stagger) is not bool:
            raise InvalidInput("stagger must be boolean")
        if type(self.run_id) is not str or not re.fullmatch("[a-f0-9]{16}", self.run_id):
            raise InvalidInput("run_id must be 16 lowercase hex digits")
        last = self.due(self.channels - 1, self.slots - 1)
        if max(self.duration_ns, last + self.deadline_ns) > MAX_NS:
            raise InvalidInput("plan exceeds signed 64-bit time range")

    @property
    def duration_ns(self) -> int:
        return self.period_ns * self.slots

    def due(self, channel: int, slot: int) -> int:
        phase = channel * self.period_ns // self.channels if self.stagger else 0
        return slot * self.period_ns + phase


def read_plan(path: Path) -> Plan:
    with path.open("rb") as stream:
        obj = _load(stream.read(MAX_BYTES + 1))
    if obj.keys() != {f.name for f in fields(Plan)}:
        raise InvalidInput("unexpected or missing plan fields")
    return Plan(**obj)


def read_events(path: Path) -> Iterator[dict]:
    with path.open("rb") as stream:
        line = 0
        while raw := stream.readline(MAX_BYTES + 1):
            line += 1
            try:
                yield _load(raw)
            except InvalidInput as exc:
                raise InvalidInput(f"event {line}: {exc}") from exc


BASE = {"run_id", "channel", "slot", "status"}


def validate(plan: Plan, event: dict) -> tuple[int, int]:
    if type(event) is not dict or not BASE.issubset(event):
        raise InvalidInput("missing required event fields")
    if event["run_id"] != plan.run_id:
        raise InvalidInput("event does not belong to this run")
    channel = _integer(event, "channel", 0, plan.channels - 1)
    slot = _integer(event, "slot", 0, plan.slots - 1)
    status = event["status"]
    if status == "done":
        if event.keys() != BASE | {"start_ns", "finish_ns"}:
            raise InvalidInput("unexpected or missing completion fields")
        start = _integer(event, "start_ns", plan.due(channel, slot), MAX_NS)
        _integer(event, "finish_ns", start, MAX_NS)
    elif status in ("dropped", "error"):
        if event.keys() != BASE:
            raise InvalidInput("unexpected fields for unfinished slot")
    else:
        raise InvalidInput("expected done, dropped or error")
    return channel, slot
