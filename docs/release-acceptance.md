# TITAN v1.0 RC — acceptance record

Owner: repository maintainer. Objective: read-only industrial evidence analysis and operational monitoring of immutable exports. Business value: repeatable change verification and triage. Threat model: unexpected writes, ambiguous timestamps, forged approval records, malformed/missing data and stale monitoring. Architecture: authorized exporter -> immutable local spool -> polling monitor -> deterministic engine -> SQLite/report -> independent health check -> operator. Optional local AI is commentary only.

## Software acceptance
- Regression suite: original 40 plus 10 release tests; CI on Windows/Linux and Python 3.11/3.13. Inspect actual job results before signoff.
- Synthetic replay: five FC06 events; compare exact diagnoses and authorization labels against expected records, all five register-5 flags. No physical attack performed.
- Benchmark: 100,000 generated events, same asset, expected 33,333 writes. Record actual time/throughput and count. No hardware SLA or end-to-end throughput target established.
- Monitoring: immutable batch ingestion, repeat poll deduplication, SQLite history, heartbeat, stale check, malformed batch, empty inbox, atomic output marker. Single worker; no concurrent writers.
- Security: malformed event/phase/time rejection, ambiguous evidence, prior HTML escaping and mocked local-only AI checks. Not a penetration test or independent audit.

## Physical-lab acceptance — OPEN
1. Export authorized original Modbus RTU and Splunk data with UTC timestamps, bus/device/unit/register, actual FC and status, baseline/readback phase and evidence IDs. Preserve original files and hashes. Explicitly map actual fields; do not invent missing values. Replay and reconcile with Splunk register-5 alert.
2. Use isolated, owner-approved test equipment only. Execute known approved and denied-record scenarios and missing/failed readback scenarios under documented safe operating constraints. Capture logs, observed physical state, alert, timestamps, expected vs observed, gaps, remediation and retest. No production write or autonomous response.
3. Export actual BACnet and Ignition point samples and verify quality mapping, units, timestamp accuracy, source identity and completeness.
4. Run local AI on approved model with synthetic evidence first. Capture model/version, latency, output and factual review; ensure unavailable AI never blocks diagnostics.
5. Run worker and independent health checker for 72 hours on target host, verify 30s polling/90s stale target, loss of collector, restart, disk full, malformed files, delayed batches and recovery. Verify external alert delivery, backup/restore, retention, permissions and operator ownership.
6. Measure end-to-end throughput, memory, disk, latency and storage growth on intended hardware; agree acceptance thresholds. Conduct independent security review and operational signoff. Authenticate sources and approval records before relying on authorization findings.

## Response
Register-5 flags and denied record matches require human review with asset owner. Potential ICS ATT&CK T0855/T0831 context is conditional on evidence. Expected false positives: maintenance; false negatives: missing telemetry, other functions/registers, cross-batch sequences. Missing data is not safety. Do not automatically alter equipment. Preserve evidence and review work orders before response.

## Release decision
Offline release candidate only. No commercial production approval. No physical lab access, real-model execution, external notifications, service installation or 72-hour stability evidence established by CI. The batch engine retains its existing report schema/version for compatibility; the RC describes the platform wrapper, not a published GitHub release tag.
