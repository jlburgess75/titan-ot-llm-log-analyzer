# Validation evidence — 2026-12-06

Local isolated execution of diagnostic.py and test_diagnostic.py: 22 tests passed, zero failures. The Git blob hashes retrieved from GitHub match the locally tested source files:
- diagnostic.py: ffef0814edb660987d59b7ad51cc1e60f4d78f49
- test_diagnostic.py: 916ca82db3a668eca278ff0f1be6d124b1eb26ff

Local synthetic replay: 14 events, 5 findings. All five register-5 writes flagged.

| Write ID | Diagnostic outcome | Authorization |
|---|---|---|
| 2 | change_verified_in_telemetry | approval_record_matched |
| 11 | readback_mismatch | unknown |
| 21 | target_already_present | unknown |
| 31 | change_verified_in_telemetry | denial_record_matched |
| 41 | verification_missing_or_failed | unknown |

Synthetic fixtures in GitHub were recreated from the original fixture values. GitHub Actions configured but run completion not observed at the time of recording. No live device, Windows host, or production validation. Raw lab log integration remains pending.
