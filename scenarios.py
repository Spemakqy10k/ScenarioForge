#!/usr/bin/env python3
"""ScenarioForge: plan benchmark runs from a validated matrix of storage stacks.

A comparison is only honest when both numbers were taken on the same stack. The matrix keeps the
stack explicit — filesystem, block layer, tool, profile, threads, block size, io depth — and the
helpers here answer what a run plan needs: validate, load, filter, summarise.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

DEFAULT_PATH = Path(__file__).with_name("data") / "matrix.json"
FILESYSTEMS = {"xfs", "ext4", "btrfs", "zfs", "mdraid0", "nvme", "tmpfs", "lustre"}
BLOCKS = {"nvme", "vdisk-qcow2", "raid6", "ceph-rbd", "iscsi"}
TOOLS = {"elbencho", "fio", "mdtest", "ior", "warp"}
PROFILES = {"smoke", "baseline", "saturation", "cold-cache", "mixed-rw", "latency-tail", "throughput-peak"}
BLOCK_SIZES = {"4k", "16k", "64k", "1m", "4m"}


@dataclass(frozen=True)
class Scenario:
    id: str
    filesystem: str
    block: str
    tool: str
    profile: str
    threads: int
    block_size: str
    io_depth: int
    object_store: str | None = None


def validate(row: Scenario) -> Scenario:
    """Reject a row the tools could not actually run. Returns the row for chaining."""
    if not row.id or any(c.isspace() for c in row.id):
        raise ValueError(f"bad scenario id {row.id!r}")
    if row.filesystem not in FILESYSTEMS:
        raise ValueError(f"unknown filesystem {row.filesystem!r}")
    if row.block not in BLOCKS:
        raise ValueError(f"unknown block layer {row.block!r}")
    if row.tool not in TOOLS:
        raise ValueError(f"unknown tool {row.tool!r}")
    if row.profile not in PROFILES:
        raise ValueError(f"unknown profile {row.profile!r}")
    if row.block_size not in BLOCK_SIZES:
        raise ValueError(f"unknown block size {row.block_size!r}")
    if row.threads < 1 or row.io_depth < 1:
        raise ValueError("threads and io depth must be >= 1")
    return row


def load(path=DEFAULT_PATH) -> list[Scenario]:
    rows = [Scenario(**r) for r in json.loads(Path(path).read_text(encoding="utf-8"))]
    seen = set()
    for r in rows:
        if r.id in seen:
            raise ValueError(f"duplicate scenario id {r.id!r}")
        seen.add(r.id)
    return rows


def save(rows: Sequence[Scenario], path=DEFAULT_PATH) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps([asdict(r) for r in rows], indent=2) + "\n", encoding="utf-8")


def filter_rows(rows, **want):
    return [r for r in rows if all(getattr(r, k) == v for k, v in want.items())]


def summary(rows):
    from collections import Counter
    return {"total": len(rows),
            "filesystems": dict(Counter(r.filesystem for r in rows)),
            "tools": dict(Counter(r.tool for r in rows)),
            "mean_threads": round(sum(r.threads for r in rows) / len(rows), 1) if rows else 0.0,
            "max_io_depth": max((r.io_depth for r in rows), default=0)}
