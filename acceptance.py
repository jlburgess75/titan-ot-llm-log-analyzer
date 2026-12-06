"""Synthetic replay and repeatable performance benchmark; never sends device commands."""
import argparse
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from diagnostic import diagnose
from titan import analyze

ROOT=Path(__file__).parent

def replay():
    r=analyze((ROOT/"synthetic_events.jsonl").read_bytes(),"jsonl","modbus",
              json.loads((ROOT/"synthetic_approvals.json").read_text(encoding="utf-8")))
    expected={"2":("change_verified_in_telemetry","approval_record_matched"),
              "11":("readback_mismatch","unknown"),
              "21":("target_already_present","unknown"),
              "31":("change_verified_in_telemetry","denial_record_matched"),
              "41":("verification_missing_or_failed","unknown")}
    observed={f["write_id"]:(f["diagnosis"],f["authorization"]) for f in r["findings"]}
    passed=observed==expected and all(f["register_5_alert"] for f in r["findings"])
    return {"synthetic_only":True,"expected":expected,"observed":observed,"passed":passed}

def benchmark(n=100000):
    if not 3<=n<=300000:
        raise ValueError("event count must be 3–300000")
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    rows=[]
    for i in range(n):
        phase=("baseline","write","verify")[i%3]
        rows.append(dict(id=str(i),ts=(start+timedelta(seconds=i)).isoformat(),
                         bus="synthetic",device="benchmark",actor="operator",unit=1,reg=5,
                         phase=phase,fc=6 if phase=="write" else 3,value=10 if phase=="baseline" else 20,status="ok"))
    t=time.perf_counter()
    report=diagnose(rows)
    elapsed=time.perf_counter()-t
    expected=(n+1)//3
    return {"events":n,"findings":len(report["findings"]),"expected_findings":expected,
            "seconds":elapsed,"events_per_second":n/max(elapsed,1e-9),
            "passed":len(report["findings"])==expected,
            "scope":"in-memory engine only; excludes ingestion, storage, rendering and network"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--events",type=int,default=100000)
    a=p.parse_args()
    result={"replay":replay(),"benchmark":benchmark(a.events)}
    print(json.dumps(result,indent=2))
    return 0 if all(x["passed"] for x in result.values()) else 1

if __name__=="__main__":
    raise SystemExit(main())
