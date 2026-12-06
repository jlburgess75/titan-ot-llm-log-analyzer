# TITAN platform contracts

## Normalized Modbus
Required fields: id, ts (ISO timezone-aware), bus, device, actor (claimed identity), unit (1–247), reg/value (0–65535), phase (baseline/write/verify), fc (3 read or 6 write), status (ok/error/unknown). Address convention must be defined by the exporter; no automatic 40001 conversion. Approval array: id, bus, device, unit, reg, actor, value, start, end, decision (allow/deny). Approvals are records, not authenticated decisions. Default 30-second window; do not correlate across intervening writes. Export explicit baseline and readback records, otherwise return unknown/missing.

Example KV (synthetic):
```
id=1 ts=2026-12-06T12:00:01Z bus=lab device=demo actor=operator unit=1 reg=5 phase=baseline fc=3 value=10 status=ok
```
Splunk JSON lines: each object has a result object containing those same fields. CSV: header names must match. The lab's raw key-value field inventory is not yet validated; map explicitly before import. Never manufacture missing evidence.

## BACnet and Ignition
CSV/JSONL fields: id, ts, asset, point, quality (good/bad/unknown), value (finite numeric). Normalize asset identifiers and quality using a documented export mapping. Point changes, data gaps and bad quality are evidence of sample behavior, not proof of a write or an attack. No authorization evaluation is attempted for point samples. No direct protocol drivers or vendor-specific export parsers.

## Operational controls
Input cap 20 MiB; malformed input fails the batch. Batch completion marker, input SHA-256, approval SHA-256, engine version, evidence IDs, counts and exit status provide traceability, not authenticity. SQLite case ID hashes the report; repeated identical cases deduplicate. Database access and backup remain operator responsibilities. Store exports and results in local-data/ or runs/ outside version control. Never commit production logs, credentials or proprietary register maps. Static HTML escapes data; no active scripts. AI sends minimized diagnostic labels to localhost only, cannot modify evidence, and returns unverified commentary.

## Validation matrix
- Modbus: known baseline, FC06, readback, denied and approved record matches, missing/stale/failed/mismatched readback, overlapping writes, malformed data.
- Point samples: value changes, bad quality, timestamp gaps; synthetic fixtures.
- Formats: JSONL, CSV, key=value and Splunk result envelopes.
- Storage: repeat-case deduplication; persistent database across runs.
- Reporting: HTML escaping; completion marker; summary and case history.
- AI: mocked localhost request, redirect rejection, invalid report/model handling; actual inference pending.
- CI: four OS/Python combinations, three CLI replays, case count check.

## Production gates (not complete)
1. Verify source identity, clocks, telemetry completeness, asset/point semantics and export schema using authorized lab evidence.
2. Replay known valid/invalid changes and controlled attack simulations in isolated lab; compare expected vs observed logs and alerts; record false positives/negatives and retest.
3. Verify vendor-specific BACnet/Ignition exports; validate bad data, duplicates, timestamps, delays, missing data and performance under intended volume.
4. Authenticate approvals and source identities, review threat model, access controls, data retention, backups, secret scanning and dependencies.
5. Add live source health, heartbeat, alert routing, operator authentication, monitoring, audit trail and fail-safe response procedures before any live deployment.
6. Validate actual Windows workstation and optional local model. Require owner signoff. No autonomous OT control.

Known limitations: no continuous ingestion, no device authentication, no verified causal attribution, no authenticated approvals, no multi-user dashboard, no production SLA, no live heartbeat. Software owner: repository maintainer.
