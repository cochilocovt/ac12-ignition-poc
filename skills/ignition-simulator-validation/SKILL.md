---
name: ignition-simulator-validation
description: Prove Ignition simulator SQL Bridge and historian delivery, cloud-outage buffering, counter reconciliation and trial-reset recovery with inspectable evidence. Use for Ignition dry runs or resilience tests, not live-machine commissioning or generic data analysis.
---

Use the user's actual test plan and acceptance gate. Simulator tests do not authorize PLC/network access. Use `ignition-gateway-ops` for resource setup or troubleshooting when available; this skill focuses on proving delivery and recovery.

## Establish independent evidence

Verify the simulator's counter, Boolean and analog values and quality. Distinguish raw OPC values from typed tags. Use a unique run/reset epoch, monotonic counter within the measurement window, machine identifier and documented sample times. Review the insert-only, one-way transaction group, trigger/startup settings, reset/handshakes OFF and Store and Forward bypass OFF before enabling it.

Record source acquisition independently of database arrival. A bounded append-only local ledger of counter events should retain counter, previous counter, source timestamp, observation timestamp, run ID, quality, initial-change and missed-event flags. It must not write SQL or feed missing rows into the tested path. Historian samples remain a separate logging path.

## Execute the requested interruption

Capture a source baseline, database rows/times and buffer/quarantine state. Interrupt only the authorized cloud path for the requested duration while local acquisition continues. Use a scoped mechanism with independent automatic cleanup and exact identifiers. Verify the interruption actually stops delivery while acquisition and backlog continue. Do not replace a network-outage test with disabling acquisition or merely changing a connection setting.

After restoring the path, verify delivery and buffer drainage. Reconcile acquired source events against persisted rows within explicit run/window boundaries. Count distinct Good-quality rows, duplicates, unexpected records, missed source events, counter resets and preserved sample times. Never create synthetic rows for observations the gateway did not acquire.

`scripts/reconcile_cycles.py` compares saved source and cycle-row JSON snapshots without contacting equipment. Run `--help` for its input contract. The helper proves only cycle-record reconciliation; separately verify historian continuity, quarantine/dropped counts, network interruption/restoration and the other plan requirements.

## Time and recovery checks

Treat source time, group capture time and database ingestion time as distinct. Inspect SQL types and timezones; preserve epoch milliseconds or timezone-aware instants. A default ingestion column added later backfills old rows with the ALTER time, so exclude those rows from latency statistics. Report normal delivery latency separately from outage recovery delay and state the clock assumptions.

Practise the actual trial reset when required: observe expiry, use the supported Reset Trial control and prove both source values and delivery resume. Quantify the gap; Store and Forward cannot reconstruct data never acquired during expiry. Keep this separate from the cloud-loss reconciliation epoch.

Export the successful configuration before disabling the test resources. Then verify the requested final state, backlog/quarantine and stopped ingestion. Record every acceptance item as passed, failed, incomplete or unverified with evidence. Do not mark the full dry run complete while trial reset, cleanup or a required path remains unproven.
