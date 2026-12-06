# TITAN OT LLM Log Analyzer

## Deterministic Diagnostic Engine v0.1

Owner: Jerald L. Burgess | Titan Tech Solutions

Offline, standard-library Python prototype for evidence-based Modbus RTU diagnostics. No LLM, serial connection, live device access, or control action is implemented.

**Objective:** Verify observed register changes independently of authorization records. **Business value:** reproducible commissioning and OT incident triage. **Threat model:** unexpected FC06 commands, missing or stale readback, misleading or incomplete telemetry. **Success:** reproducible synthetic findings and passing unit tests.

Architecture: lab telemetry -> normalized JSONL -> validation -> asset/time correlation -> technical diagnosis + independent approval matching -> JSON evidence -> future AI explanation.

Source: [Modbus RTU Write Detection Lab](https://github.com/jlburgess75/ot-ics-modbus-rtu-write-detection-lab). Existing Splunk rule: `index=main modbus_rtu_write fc=6 | where reg=5`. This flags activity, not proof of unauthorized behavior. Potential ATT&CK ICS T0855 / T0831 context requires independent evidence.

## Windows 11
Install Python 3.11+ and download or clone this repository. Open PowerShell in the repository root.

```powershell
py -3 --version
py -3 -m unittest -v
py -3 diagnostic.py synthetic_events.jsonl --approvals synthetic_approvals.json --output my_results.json
Get-Content my_results.json
```

No third-party Python dependencies. Linux: replace py -3 with python3.

## Input contract
Each JSONL event contains id, ts (timezone-aware ISO timestamp), bus, device, actor (claimed identity), unit (1–247), reg and value (0–65535), phase (baseline/write/verify), fc (3 for reads, 6 for writes), and status (ok/error/unknown). Approval JSON array contains id, bus, device, unit, reg, actor, value, start, end, decision (allow/deny). Approval matching does not authenticate actor identity or the approval source.

Default 30-second correlation window; no crossing intervening writes. Same-time write evidence is ambiguous. Missing evidence is not a negative finding. Invalid input exits 2 with an error. Successful processing exits 0 and emits JSON with event counts and evidence IDs; zero writes is not proof of safety.

## Response and validation
Register-5 activity: review work order, asset identity, raw transaction evidence and change history. Denial match: escalate for human review, not automatic containment. Expected false positives: approved maintenance; false negatives: missing events, other function codes/registers, unobserved writes. Tune only after validating source coverage and clock alignment.

Synthetic replay is not a live attack. The original lab documents hardware activity; this module has not been validated against raw lab logs or Windows hardware. Local isolated Python execution of the original package passed 22 tests. GitHub CI is a separate validation gate. No heartbeat or streaming ingestion exists yet; batch event counts, exit codes and CI logs provide limited observability. Production deployment is not approved.

## Roadmap
Raw Splunk adapter and timestamp/coverage validation; replay authorized lab evidence; source authentication; historical cases; AI explanations; operational health checks and dashboards.

Related portfolio: [OT SOC](https://github.com/jlburgess75/ot-ics-soc-detection-lab), [SOC](https://github.com/jlburgess75/soc-detection-lab), [Linux detection](https://github.com/jlburgess75/cysa-linux-attack-chain-splunk).
