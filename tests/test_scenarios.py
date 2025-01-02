import json
import sys
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scenarios import Scenario, filter_rows, load, save, summary, validate  # noqa: E402


def row(**kw):
    base = dict(id="xfs-nvme-elbencho-baseline", filesystem="xfs", block="nvme", tool="elbencho",
                profile="baseline", threads=16, block_size="1m", io_depth=32)
    base.update(kw)
    return Scenario(**base)


class ValidationTests(unittest.TestCase):
    def test_accepts_real_row(self):
        self.assertEqual(validate(row()).id, "xfs-nvme-elbencho-baseline")

    def test_rejects_unknown_tool(self):
        with self.assertRaises(ValueError):
            validate(row(tool="dd"))

    def test_rejects_zero_depth(self):
        with self.assertRaises(ValueError):
            validate(row(io_depth=0))


class MatrixTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "m.json"
            save([row()], p)
            self.assertEqual(load(p), [row()])

    def test_duplicate_ids_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "m.json"
            p.write_text(json.dumps([asdict(row())] * 2), encoding="utf-8")
            with self.assertRaises(ValueError):
                load(p)

    def test_filter_and_summary(self):
        rows = [row(), row(id="btrfs-nvme-fio-smoke", filesystem="btrfs", tool="fio", profile="smoke")]
        self.assertEqual([r.id for r in filter_rows(rows, tool="fio")], ["btrfs-nvme-fio-smoke"])
        self.assertEqual(summary(rows)["total"], 2)
