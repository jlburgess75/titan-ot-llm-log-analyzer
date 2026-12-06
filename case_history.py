"""Read historical TITAN case records from a local SQLite database."""
import argparse
import json
import sqlite3
from pathlib import Path
from titan import history

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("database",type=Path)
    p.add_argument("--limit",type=int,default=20)
    a=p.parse_args()
    if not a.database.is_file() or not 1<=a.limit<=1000:
        p.error("existing database and limit 1–1000 required")
    try:
        print(json.dumps(history(a.database,a.limit),indent=2))
    except (sqlite3.Error,OSError,ValueError) as e:
        p.exit(2,f"History error: {e}\n")

if __name__=="__main__": main()
