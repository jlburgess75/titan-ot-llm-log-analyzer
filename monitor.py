"""Single-worker, read-only file spool monitor. Publish immutable .jsonl batches atomically."""
import argparse
import json
import logging
import os
import sqlite3
import time
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from titan import analyze, read, digest, canonical, save_case, dashboard

LOG = logging.getLogger("titan.monitor")

def now():
    return datetime.now(timezone.utc).isoformat()

def atomic(path, text):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def cycle(inbox, out, protocol="modbus", approvals=(), stale=90):
    """One poll. Preserve inputs; deduplicate by data and configuration hash."""
    out.mkdir(parents=True,exist_ok=True)
    if not inbox.is_dir() or inbox.resolve()==out.resolve():
        raise ValueError("separate existing inbox required")
    state_path=out/"heartbeat.json"
    previous={}
    if state_path.exists():
        previous=json.loads(read(state_path))
    last=previous.get("last_nonempty_batch")
    errors=0
    processed=0
    skipped=0
    count=0
    # Single worker per output directory; files must be immutable after publication.
    for path in sorted(inbox.glob("*.jsonl")):
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("not a regular non-symlink input")
            data=read(path)
            token=digest(canonical([digest(data),protocol,approvals,30]).encode())
            folder=out/token
            if (folder/"complete.json").is_file():
                skipped+=1
                continue
            report=analyze(data,"jsonl",protocol,approvals)
            folder.mkdir(exist_ok=True)
            case=save_case(out/"cases.sqlite",report)
            atomic(folder/"report.json",canonical(report))
            atomic(folder/"dashboard.html",dashboard(report))
            atomic(folder/"complete.json",canonical({"case_id":case,"utc":now(),"input_sha256":report["input_sha256"]}))
            processed+=1
            count+=report["input_event_count"]
            if report["input_event_count"]:
                last=now()
        except (OSError,ValueError,KeyError,TypeError,AttributeError,sqlite3.Error,RecursionError) as e:
            errors+=1
            LOG.error("batch rejected %r: %r",path.name,str(e))
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(last)).total_seconds() if last else None
    state={"utc":now(),"last_nonempty_batch":last,"processed":processed,"skipped":skipped,"errors":errors,"events":count,
           "status":"degraded" if errors else "no_recent_batch" if age is None or age>stale else "receiving_batches",
           "coverage":"unknown","notice":"Batch arrival is not proof of live telemetry or equipment health."}
    atomic(state_path,canonical(state))
    LOG.info("%s",canonical(state))
    return state

def check(path, max_age=90):
    state=json.loads(read(path))
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(state["utc"])).total_seconds()
    return {"heartbeat_age_seconds":age,"worker_fresh":0<=age<=max_age,
            "status":state["status"],"coverage":state["coverage"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inbox",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--protocol",choices=["modbus","bacnet","ignition"],default="modbus")
    p.add_argument("--approvals",type=Path)
    p.add_argument("--interval",type=int,default=30)
    p.add_argument("--stale",type=int,default=90)
    p.add_argument("--once",action="store_true")
    p.add_argument("--check",type=Path)
    a=p.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        if a.interval<=0 or a.stale<=0:
            raise ValueError("positive intervals required")
        if a.check:
            result=check(a.check,a.stale)
            print(canonical(result))
            return 0 if result["worker_fresh"] and result["status"]=="receiving_batches" else 2
        if not a.inbox or not a.out:
            raise ValueError("inbox and output required")
        approvals=json.loads(read(a.approvals)) if a.approvals else []
        if not isinstance(approvals,list):
            raise ValueError("approvals must be array")
        while True:
            state=cycle(a.inbox,a.out,a.protocol,approvals,a.stale)
            if a.once:
                return 2 if state["errors"] else 0
            time.sleep(a.interval)
    except KeyboardInterrupt:
        return 0
    except (OSError,ValueError,KeyError,TypeError,AttributeError,sqlite3.Error,RecursionError) as e:
        LOG.error("monitor failed: %r",str(e))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
