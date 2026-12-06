import json
import tempfile
import unittest
from pathlib import Path
from titan import analyze, dashboard, history, save_case, llm_prompt, load_rows, explain

ROOT = Path(__file__).parent

class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.data=(ROOT/"synthetic_events.jsonl").read_bytes()
        self.approvals=json.loads((ROOT/"synthetic_approvals.json").read_text())
    def test_modbus(self):
        r=analyze(self.data,"jsonl","modbus",self.approvals)
        self.assertEqual(r["input_event_count"],14)
        self.assertEqual(len(r["findings"]),5)
    def test_no_data(self):
        r=analyze(b"","jsonl","modbus")
        self.assertEqual(r["coverage"],"unknown")
        self.assertIn("No telemetry",explain(r))
    def test_bad_data(self):
        with self.assertRaises(ValueError): analyze(b"bad","jsonl","modbus")
    def test_kv(self):
        self.assertEqual(load_rows(b'id=one actor="test operator"',"kv"),[{"id":"one","actor":"test operator"}])
    def test_splunk(self):
        self.assertEqual(load_rows(b'{"result":{"id":"one"}}',"splunk-json"),[{"id":"one"}])
    def test_csv(self):
        self.assertEqual(load_rows(b'id,value\na,1\n',"csv"),[{"id":"a","value":"1"}])
    def test_bad_csv(self):
        with self.assertRaises(ValueError): load_rows(b'id,value\na\n',"csv")
    def test_duplicate_kv(self):
        with self.assertRaises(ValueError): load_rows(b'id=a id=b',"kv")
    def test_point_gap_and_quality(self):
        r=analyze((ROOT/"fixtures/points.csv").read_bytes(),"csv","bacnet")
        self.assertIn("sample_gap",r["finding_counts"])
        self.assertIn("quality_not_good",r["finding_counts"])
        self.assertTrue(all(f["authorization"]=="not_evaluated" for f in r["findings"]))
    def test_ignition(self):
        r=analyze((ROOT/"fixtures/points.csv").read_bytes(),"csv","ignition")
        self.assertEqual(r["protocol"],"ignition")
    def test_case_dedup(self):
        r=analyze(self.data,"jsonl","modbus")
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"cases.sqlite"
            self.assertEqual(save_case(db,r),save_case(db,r))
            self.assertEqual(len(history(db)),1)
    def test_html_escape(self):
        r=analyze(self.data,"jsonl","modbus")
        r["findings"][0]["asset"]="<script>alert(1)</script>"
        self.assertNotIn("<script>",dashboard(r))
    def test_prompt_no_raw_asset(self):
        r=analyze(self.data,"jsonl","modbus")
        self.assertNotIn("synthetic",llm_prompt(r))
    def test_approval_separation(self):
        r=analyze(self.data,"jsonl","modbus",self.approvals)
        self.assertTrue(any(f["diagnosis"]=="change_verified_in_telemetry" and f["authorization"]=="denial_record_matched" for f in r["findings"]))

if __name__=="__main__": unittest.main()
