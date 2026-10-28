# Simulator dry-run execution — 2026-10-28

Status: D3–D6 demonstrated; D7 trial reset and D8 final shutdown remain in progress. This record supersedes the earlier Phase 3 stop point for the user's subsequently authorized simulator work. No real PLC or machine-network connection was made.

## Runtime and configuration

Ignition Standard 8.3.10 (b2026100610), installation `C:\ignite`, local Gateway 8088. Project `AC12_POC` (AC12 Simulator POC), provider `default`. The existing `ostomy_bag` project was preserved. Only the local `SIM` Programmable Device Simulator was configured; no real device was created.

CloudDB uses the Supabase **Session pooler** on port 5432, PostgreSQL database `postgres`, private schema `ac12`, writer `ignition_writer`. JDBC now uses `sslmode=verify-full` with the public Supabase CA at `C:/ignite/data/ac12-poc-ca/supabase-prod-ca-2021.crt`. The actual saved connection was Valid and both logging paths authenticated through it. CA SHA-256: `700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7`. See `simulator/evidence/clouddb-safe-settings.json`; credentials remain outside Git.

CloudHistorian is a SQL Historian on CloudDB. Its initial Running badge concealed a sink initialization error: duplicate scheduled `taghistorydatasourcesink.prune_task[clouddb/cloudhistorian]`. Disabling **Data Pruning** on this provider restored delivery of retained data. Pruning is now **disabled**, with one-month partitioning retained. This is the observed POC workaround, not a claim that retention is configured for production. No queue was cleared and no vendor historian table was modified. The later cloud interruption recovered automatically.

## D3 — local source

The simulator has a 1,000 ms base rate, repeat enabled, legacy mode disabled, and three instructions in `simulator/exports/successful/sim_program.csv`. The raw counter function could return fractional OPC values; the subscribed Ignition Counter tag is Int8 and was verified to advance in whole increments about every two seconds. The bounded test does not reach its ramp wrap point.

`[default]SIM_TEST` contains Counter (Int8), Boolean, Analog (Float8), MachineId (`SIM_ONLY`), RunId, and SourceGood. The three OPC tags are read-only and historized to CloudHistorian, Periodic 1 second, deadband off. Run ID: `sim-58a0d79f-c1ff-4bb5-a763-c7c9ce6dba33`.

The Counter event records source observations independently in `C:\ignite\data\ac12-poc-sim\acquisition.jsonl`. It records no SQL data and cannot conceal a failed transaction group. The deployed tag JSON uses a tab-indented event function body, not another `def valueChanged` wrapper. Tag resources were loaded through the supported Modes > Scan File System operation and verified in Designer and Postgres. `setup_sim_tags.py` is a guarded alternate importer; it was **not executed** and aborts when the folder already exists.

## D4 — cycle and history paths

`SIM_CycleLog` is a Standard transaction group, 250 ms timer, explicit CloudDB, table `ac12.sim_cycle_log`, **OPC to DB**, **Insert new row**. Six tag-reference items use the group direction; a triggered Int8 expression captures `sample_at_ms = millisBetween(toDate(0), now())`.

Trigger: SIM_TEST/Counter, active on value change. Prevent trigger caused by group start ON; reset trigger OFF; success/failure handshakes OFF. Store and Forward bypass OFF. Bad-quality payload fields store NULL; quality is recorded. SourceGood records all three source qualities. The group was saved and runtime counters showed zero failed executions and zero OPC/tag writes. Bad-quality failure behavior beyond the trial test has not been separately fault-injected.

Actual column mapping: `Analog` double precision, `Boolean` boolean, `Counter` bigint, `MachineId`/`RunId` varchar, `SourceGood` boolean, `sample_at_ms` bigint, `t_stamp` timestamp without time zone, `quality_code` integer, default integer index `sim_cycle_log_ndx`. Added `row_id` generated from RunId:Counter and `ingested_at` timestamptz default clock_timestamp(). No unique constraint was added to hide duplicate behavior.

The Supabase migration runner could neither own this table nor SET ROLE to its existing writer. The exact additive DDL in `simulator/cycle-context.sql` was therefore executed through the existing CloudDB writer connection in Designer. An initial Designer RPC failed because communication was read-only; switching that console session to read/write allowed the operation. No role privileges were broadened.

Saved evidence: group action/insert/trigger/handshake/options screenshots; gzip resource and decompressed XML in `simulator/exports/successful/`. Missing serialized properties are defaults, not evidence of false; the screenshots establish the resolved settings. Both cycle rows and three-tag history reached Supabase with quality 192.

## D5–D6 — cloud-only outage and reconciliation

`simulator/cloud-outage.ps1` created one temporary outbound firewall rule limited to Ignition Gateway's Java executable, the resolved pooler IPs, and TCP 5432. It ran independently of the agent with exact-rule cleanup in finally. It waited for an explicit local start signal before applying the interruption.

| Measurement | Observed result |
|---|---|
| Block start UTC | 2026-10-28 08:21:03.7493777 (13:51:03.749 IST) |
| Restore UTC | 2026-10-28 08:26:04.8945517 (13:56:04.895 IST) |
| Actual blocked duration | 301.145 seconds; helper requested 300 seconds plus cleanup overhead |
| Independent source baseline/end | Counter 1429 → 1580 |
| Acquired Good events | 151; no missed-event flags; continuous +1 chain |
| Persisted Good cycles in (1429,1580] | 151 distinct rows/IDs; none missing, unexpected or duplicated |
| Last cycle arrival after restoration | 7,477 ms |
| Observed pending points | 3 before, 105 then 231 during, 3 with normal ongoing ingestion after |
| Quarantined / dropped | 0 / 0 in saved pre/during/recovery views |
| Historian during the blocked window | 298 distinct Good samples per tag; max intersample gap 2,002 ms |
| Firewall cleanup | Exact test rule removed; helper terminated |

During the block, server rows stopped at counter 1428 while the local ledger continued. No SQL connection was disabled and source acquisition continued. The 231 figure is an observed intermediate backlog, **not a measured peak**. A few newly acquired points pending during normal collection is not literal zero; final idle drainage will be checked on shutdown.

The source event timestamps and group capture timestamps are distinct. Cycle group captures were 432–1,040 ms after their corresponding source timestamps in the outage epoch. Captured sample times remained in their original outage interval while server ingestion occurred after restoration; old times were not replaced with arrival time. This proves the saved acquisition/capture mapping for the measured epoch, not an atomic PLC snapshot.

Historian `t_stamp` is Unix epoch milliseconds, `dataintegrity` is its quality column. Cycle `t_stamp` reflects gateway local Asia/Calcutta wall time; interpreting it in that zone matches `sample_at_ms` within 3 ms in the initial check. Writer DB sessions use UTC. Use explicit epoch fields or timezone conversion, not an implicit UTC interpretation of timestamp-without-zone. Historian partition boundaries follow the gateway's local month.

Normal post-recovery window 08:27–08:40 UTC: 390 cycle samples, group-capture-to-ingestion median 1,341 ms, p95 1,387 ms, max 1,588 ms. This assumes aligned laptop/database clocks; no independent NTP accuracy measurement was made. It excludes the outage and rows backfilled when the ingestion column was added. It is not source-to-ingestion latency.

Reproduce the bounded checks using `verify-outage.sql`, `verify-history.sql`, `verify-latency.sql`, and `skills/ignition-simulator-validation/scripts/reconcile_cycles.py` against the saved JSON. The helper covers cycle reconciliation; separate runtime/screenshots cover network interruption, historian and quarantine.

## D7 — trial reset

Pending natural expiry, supported Reset Trial action, resumed acquisition/delivery and measured gap. Restarting the Gateway is not used as a substitute. The current uninterrupted epoch remains distinct from any trial acquisition gap.

## D8 — exports and final state

Successful live simulator/group/tag/provider references are exported under `simulator/exports/successful/`. Final simulator shutdown, idle buffer state and stopped ingestion remain pending until after the trial reset.

## Reusable workflow

Source-controlled skills are in `skills/ignition-gateway-ops/` and `skills/ignition-simulator-validation/`. `simulator/WORKFLOW_LOG.md` records decisions, failed approaches and corrections from this execution. The skills contain no credentials and authorize no extra runtime actions.
