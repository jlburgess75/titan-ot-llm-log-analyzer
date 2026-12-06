# TITAN Industrial Intelligence Platform — v1.0 release candidate (offline scope)
Owner: Jerald L. Burgess | Titan Tech Solutions

An offline industrial diagnostic software prototype. Deterministic evidence is the source of truth; AI commentary is optional and never changes evidence. No live PLC, BACnet, Ignition, Splunk, or serial connection, and no automatic equipment control.

## Objective and architecture
Business value: reproducible OT incident triage, configuration-change verification and commissioning diagnostics. Threat model: unexpected register changes, missing/stale evidence, malformed logs, untrusted identity and approval records, misleading AI explanations.

Exported telemetry -> format adapter -> validated normalized events -> deterministic Modbus correlation or point-sample analysis -> independent authorization result -> SQLite case storage -> JSON/HTML report -> optional local AI explanation. Owner: repository maintainer. Success: reproducible synthetic reports, all automated tests pass, then independent replay of authorized laboratory exports. Production use is blocked pending source, safety, security and operational validation.

## Windows 11 quick start
Install Python 3.11+ and Git, or download the ZIP from GitHub. In PowerShell:

```powershell
git clone https://github.com/jlburgess75/titan-ot-llm-log-analyzer.git
cd titan-ot-llm-log-analyzer
py -3 --version
py -3 -m unittest -v
New-Item -ItemType Directory -Force runs
py -3 titan.py synthetic_events.jsonl --approvals synthetic_approvals.json --out runs/modbus --db runs/cases.sqlite
py -3 titan.py fixtures/points.csv --format csv --protocol bacnet --out runs/bacnet --db runs/cases.sqlite
py -3 titan.py fixtures/points.csv --format csv --protocol ignition --out runs/ignition --db runs/cases.sqlite
Start-Process runs/modbus/dashboard.html
py -3 case_history.py runs/cases.sqlite
```

Output directories must not already exist. Choose new names on subsequent runs. Linux: use python3 instead of py -3. Standard library only for core software.

## Optional local AI
Install Ollama separately and provision an approved local model (not supplied). With the local server running, replace MODEL_NAME with the installed model name:
```powershell
py -3 local_ai.py runs/modbus/report.json --model MODEL_NAME --output runs/modbus/ai-commentary.json
```
Only localhost 127.0.0.1:11434 is addressed; proxy and redirects disabled. Model commentary is separate from the report and requires human review. Do not use cloud-backed models or submit sensitive production evidence. This interface has mocked tests; a real model has not been exercised here.

## Inputs and outputs
See [data contracts and validation](docs/platform.md). Supported formats: normalized JSONL, CSV, key=value lines, Splunk JSON lines with result objects. These are explicit export contracts, not universal vendor parsers. No phase, actor, or success status is guessed.

Each run writes report.json, dashboard.html, summary.txt, llm_prompt.txt, complete.json and a case database (unless --db selects an existing persistent database). Completion marker written last; a missing marker indicates incomplete processing. Exit 0 means completed analysis, not safe equipment. Exit 2 means input or execution failure. Batch logs go to stderr. Coverage remains unknown even when samples arrive. The dashboard is static, not a live monitor.

## Detection and response
Original [Modbus RTU Write Detection Lab](https://github.com/jlburgess75/ot-ics-modbus-rtu-write-detection-lab) uses `index=main modbus_rtu_write fc=6 | where reg=5`. A register-5 flag is independent of change verification and authorization. T0855 and T0831 are potential ATT&CK ICS contexts, not automatic technique attribution. Approved maintenance may trigger the rule; unobserved writes and other functions/registers can escape it. Review source coverage, timestamps, work orders and asset history. No automatic containment or control actions.

## Validation
Original 22 deterministic tests were rerun locally with matching source/test blob hashes and passed. New adapter, case, dashboard and mocked AI tests are added; GitHub Actions is configured for Windows/Linux and Python 3.11/3.13. The v0.6 workflow passed on all four matrix jobs; release-candidate verification is separate. Synthetic replay is not a live attack. See docs/validation.md for historical v0.1 evidence and docs/platform.md for remaining gates.

Related portfolio: [OT SOC](https://github.com/jlburgess75/ot-ics-soc-detection-lab), [SOC](https://github.com/jlburgess75/soc-detection-lab), [Linux detection](https://github.com/jlburgess75/cysa-linux-attack-chain-splunk).

## Continuous offline monitoring (v0.7–v1.0 RC)
Run a single worker with a dedicated inbox and output directory. Publish complete, immutable normalized JSONL batches by atomic rename; do not split a Modbus baseline/write/readback sequence across files. No live equipment access. Example in PowerShell:
```powershell
New-Item -ItemType Directory -Force local-data/inbox
Copy-Item synthetic_events.jsonl local-data/inbox/demo.jsonl
py -3 monitor.py --inbox local-data/inbox --out runs/monitor --approvals synthetic_approvals.json
```
In a second PowerShell window:
```powershell
py -3 monitor.py --check runs/monitor/heartbeat.json
py -3 acceptance.py --events 100000
```
Heartbeat defaults to a 30-second polling delay, 90-second freshness threshold; slow processing can extend the interval. Exit 2 from the health check means investigate. Run the checker independently (e.g., Windows Task Scheduler); external alert delivery is not installed. The worker preserves source files, deduplicates identical batches/configuration, stores cases and publishes atomic reports and completion markers. Failed batches remain in the inbox and are retried; review and move them out manually after retaining evidence. No cross-batch correlation, service installation, automatic containment or proof of source coverage. Restrict filesystem permissions, use one worker per output directory, and enforce retention externally. See [release acceptance](docs/release-acceptance.md).
