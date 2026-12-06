import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
from monitor import cycle, check, atomic
from acceptance import replay, benchmark
from titan import analyze
from diagnostic import diagnose
from test_diagnostic import sequence, event

ROOT=Path(__file__).parent

class ReleaseTests(unittest.TestCase):
    def test_replay(self): self.assertTrue(replay()["passed"])
    def test_benchmark(self): self.assertTrue(benchmark(1000)["passed"])
    def test_monitor_restart(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); inbox=root/"in"; inbox.mkdir(); out=root/"out"
            (inbox/"batch.jsonl").write_bytes((ROOT/"synthetic_events.jsonl").read_bytes())
            self.assertEqual(cycle(inbox,out)["processed"],1)
            self.assertEqual(cycle(inbox,out)["skipped"],1)
            self.assertTrue(check(out/"heartbeat.json")["worker_fresh"])
            self.assertEqual(len(list(out.glob("*/complete.json"))),1)
    def test_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); inbox=root/"in"; inbox.mkdir()
            self.assertEqual(cycle(inbox,root/"out")["status"],"no_recent_batch")
    def test_bad_batch(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); inbox=root/"in"; inbox.mkdir()
            (inbox/"bad.jsonl").write_text("bad")
            self.assertEqual(cycle(inbox,root/"out")["status"],"degraded")
    def test_stale_heartbeat(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"heartbeat.json"
            atomic(p,json.dumps(dict(utc=(datetime.now(timezone.utc)-timedelta(seconds=120)).isoformat(),status="receiving_batches",coverage="unknown")))
            self.assertFalse(check(p)["worker_fresh"])
    def test_tied_read(self):
        rows=sequence()+[event(4,"verify",10,ts=sequence()[2]["ts"])]
        self.assertEqual(diagnose(rows)["findings"][0]["diagnosis"],"ambiguous_order")
    def test_naive_timestamp(self):
        rows=sequence()
        rows[0]["ts"]="2026-12-06T12:00:01"
        with self.assertRaises(ValueError): diagnose(rows)
    def test_no_fabricated_approval(self):
        r=diagnose(sequence())
        self.assertEqual(r["findings"][0]["authorization"],"unknown")
    def test_invalid_phase(self):
        rows=sequence()
        rows[0]["fc"]=6
        with self.assertRaises(ValueError): diagnose(rows)

if __name__=="__main__": unittest.main()
