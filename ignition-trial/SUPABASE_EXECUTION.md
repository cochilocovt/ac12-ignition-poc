# Supabase execution record

Verified 2026-10-28 (Asia/Calcutta). Source: the user's connected Supabase plugin, project dashboard parameters, local gateway UI and connection tests from this laptop. The authorized Phase 3 stop point is reached: CloudDB is VALID, CloudHistorian is RUNNING, and Store and Forward is FULLY OPERATIONAL. Phase 4 was not started.

## Completed database work

- Project `ac12-poc` (`yvjbawzwjnilwuddaikj`) is ACTIVE_HEALTHY in `ap-northeast-2`, in the existing VEEMAP Utd. Free organization.
- PostgreSQL 17.11 uses database `postgres`. `ac12` is the private schema, not a second database.
- Migration `20261028054156_prepare_ac12_ignition_writer` created the separate LOGIN role and schema. See [applied setup SQL](sql/prepare_supabase_writer.sql).
- `ignition_writer` owns `ac12`, can CONNECT and create its own tables/partitions/sequences there, and has no superuser, database-creation, role-creation, replication, or RLS-bypass attributes. It cannot create objects in `public` or assume `postgres`.
- PUBLIC, `anon`, and `authenticated` lack schema USAGE. No API-role grant was added. The Data API's exposed-schema setting was not changed.
- CREATE TABLE, identity-sequence allocation, INSERT, UPDATE, SELECT, DELETE, and DROP were tested under `SET LOCAL ROLE ignition_writer`. The disposable probe and sequence were removed. Later, the authenticated Ignition client automatically created six historian metadata tables; no measurement partition or cycle table has been created.
- Writer defaults are `search_path=ac12` and `TimeZone=UTC`. A known UTC instant converted correctly to Asia/Calcutta.
- The temporary membership used for schema ownership was revoked. Supabase's bootstrap admin membership remains with SET=false and INHERIT=false, as documented by Supabase.
- After role-only setup, security and performance advisors returned no findings. After historian initialization, security still returned none; informational performance notices for Ignition-managed tables are recorded below.

The earlier failed script left neither role nor schema. The first plugin migration attempt was also rolled back: PostgreSQL required default-privilege changes to run as the writer itself. One corrected attempt succeeded; only the successful migration is recorded.

## Connection parameters

These are separate nonsecret fields, not a credential-bearing connection string.

| Field | Verified value |
|---|---|
| Method | Supavisor Session pooler |
| Host | `aws-0-ap-northeast-2.pooler.supabase.com` |
| Port | `5432` |
| Database | `postgres` |
| Gateway username | `ignition_writer.yvjbawzwjnilwuddaikj` |
| Password | Configured under explicit user authorization; saved as an Embedded Secret in CloudDB; value excluded from this repository |
| Client SSL setting | User-locked `sslmode=require`; CloudDB is VALID; certificate/hostname verification in JDBC remains open |
| Pool size | 15 per database/role combination |
| Maximum pooler clients | 200 |
| Compute | Nano |
| PostgreSQL max_connections | 60 |
| Ignition maximum active connections | 8 |

PowerShell `Test-NetConnection` to this host on 5432 returned True. Only the known cloud endpoint was tested.

The initial system-trust TLS probe failed with UntrustedRoot. Retesting with the public Supabase CA linked by this project's dashboard passed certificate-chain and hostname verification over TLS 1.3 (TLS_AES_256_GCM_SHA384). This proves this laptop can validate the endpoint with that CA. Actual password authentication is now separately demonstrated by CloudDB's VALID status, two writer backend sessions and successful automatic metadata DDL. The Python probe does not prove JDBC trust.

Public CA: [supabase-prod-ca-2021.crt](certificates/supabase-prod-ca-2021.crt). SHA-256: `700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7`. Source: [project-dashboard certificate link](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt).

Reusable credential-free probe: [check_supabase_tls.py](../tools/check_supabase_tls.py). Supply `--host` with the Session pooler hostname above and `--ca` with the public certificate path. It only accepts Supabase pooler hostnames and uses port 5432 with certificate and hostname verification enabled.

Server-side SSL enforcement is currently off. CloudDB requires TLS through its configured client mode. No enforcement setting or trust store was changed. The plan's stronger JDBC `verify-full` check remains open; `require` alone does not verify the server's identity. Supabase's `pg_stat_ssl` reported ssl=false for the writer's pooler-to-database backends. That describes the internal backend leg, not the JDBC-to-pooler leg, and is not evidence that the client connection used plaintext.

## Gateway and buffering result

- `CloudDB`: PostgreSQL, VALID; Session pooler on 5432; database `postgres`; private schema `ac12`; separate writer login. Existing PostgreSQL defaults `autosave=always` and `cleanupSavepoints=true` were retained.
- `CloudHistorian`: SQL Historian, enabled, RUNNING, data source `CloudDB`. Partitioning is enabled; pre-processed partitions are disabled. Creation defaults include pruning enabled at age 1 Month; no custom retention tuning was applied.
- CloudDB Store and Forward: FULLY OPERATIONAL, forwarding policy ALL, with `cloudhistorian` / Tag History / Tag Historical Data registered. The initial STORAGE ONLY status changed to FULLY OPERATIONAL after the SQL Historian registered its sink.
- Buffer settings inspected: forward rate 1,000 ms; engine scan 100 ms; memory-to-disk threshold 30,000 ms or 10,000 items; batch size 10,000. Primary and secondary maintenance values are 0, meaning no configured maintenance limit. These installed defaults were retained.
- Pending, quarantined, dropped, memory and disk records were zero. The quarantine list was empty. This is readiness evidence; outage recovery has not been tested.
- C: was Healthy/NTFS, total 495,341,006,848 bytes, free 312,308,211,712 bytes. Cache growth remains unmeasured.

The six automatically created metadata tables are `sqlth_annotations`, `sqlth_drv`, `sqlth_partitions`, `sqlth_sce`, `sqlth_scinfo` and `sqlth_te`, all owned by `ignition_writer` in `ac12`. Their time-related columns observed so far are BIGINT. No `sqlt_data_*` measurement partition or cycle log exists yet.

Screenshots: [CloudDB VALID](evidence/2026-10-28/clouddb-valid.jpg), [CloudHistorian RUNNING](evidence/2026-10-28/cloudhistorian-running.jpg), [operational buffering](evidence/2026-10-28/store-forward-status.jpg), [registered pipeline](evidence/2026-10-28/store-forward-pipeline.jpg).

## Capacity, retention and time

The existing plan is Free; no subscription or add-on was changed. Published limits checked on 2026-10-28: 500 MB database, shared CPU/500 MB RAM, 5 GB egress plus 5 GB cached egress, and two active projects. Free projects may pause after one week of inactivity. The observed database size was 10,917,555 bytes before ingestion.

No custom POC retention policy was selected. CloudHistorian currently retains its creation default of pruning enabled at age 1 Month. Size growth and the required retention period remain to be measured before a longer collection run. Free projects need their own exports; the paid-plan backup retention guarantees are not an acceptance claim for this project.

UTC instants are the intended sample/ingestion policy. Writer sessions default to UTC, and display conversion to Asia/Calcutta was tested. Metadata time columns are BIGINT; measurement/cycle column types, actual sample-to-ingestion timestamp semantics and latency remain unverified.

## Remaining work and dependencies

| Plan item | Status |
|---|---|
| C1 | Complete: project, region, plan/capacity and connection limits recorded |
| C2 | Complete: role/schema, permission tests and password configuration |
| C3 | Complete: Session pooler fields recorded and Embedded Secret saved in CloudDB |
| C4 | Complete: DNS/TCP, actual writer authentication and client-created metadata tables verified |
| C5 | CA/hostname validation passed in the Python probe; actual JDBC remains on locked require mode, so identity verification is open |
| C6 | UTC role setting/conversion passed; actual ingestion table types and timestamp semantics pending |
| D1-D2 | Complete: CloudDB VALID, CloudHistorian RUNNING, disk-buffer configuration and empty quarantine inspected through the gateway UI |
| D3-D8 | Not started: the user-defined stop is before Phase 4; simulator ingestion and outage reconciliation remain untested |
| G5-G7, I3 | Actual cycle schema, quality columns, counter epochs and sample/ingest timestamps do not yet exist; bounded production validation remains pending |

No PLC or machine-network connection, ping, scan or write was performed. Live PLC-dependent tasks remain outside the authorized work.

## Credential status and authorized stop

The role was initially created without a password. On 2026-10-28 the user explicitly authorized setting its password through the Supabase plugin, and the credential update succeeded. The value is not recorded in project files or migration history. Actual writer authentication was subsequently verified through CloudDB.

Ignition administrator sign-in was verified. No database connections or historians existed before this configuration. The writer credential was entered as an Embedded Secret under user authorization and is separate from the Ignition administrator credential.

The user subsequently removed the connection-string restriction, allowing the gateway configuration to finish. Complete connection strings remain excluded from repository files and screenshots. The no-PLC-contact restriction and the stop before Phase 4 remain in force. No further execution is authorized by this record.

See [verification SQL](sql/verify_supabase_writer.sql), the [initial role/catalog snapshot](supabase-verification.json), and [completed runtime evidence](supabase-runtime-verification.json). Catalog and SET ROLE tests are separate from the actual gateway authentication result.

## Advisor observations

Security advisors returned no findings after historian initialization. Performance advisors reported INFO notices: [missing primary keys](https://supabase.com/docs/guides/database/database-linter?lint=0004_no_primary_key) on `sqlth_sce` and `sqlth_partitions`, and [five unused indexes](https://supabase.com/docs/guides/database/database-linter?lint=0005_unused_index) on the freshly initialized historian metadata tables. These Ignition-managed definitions were retained; no application schema redesign or index deletion was performed. The full findings are in the runtime evidence.

## Sources

- [Supabase role-membership ownership fix](https://supabase.com/kb/troubleshooting/cant-revoke-a-role-membership-granted-by-supabase_admin)
- [Postgres roles](https://supabase.com/docs/guides/database/postgres/roles)
- [Connection methods](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [TLS enforcement and certificate verification](https://supabase.com/docs/guides/platform/ssl-enforcement)
- [Current plan limits](https://supabase.com/pricing)
- [Backup scope and Free-plan exports](https://supabase.com/docs/guides/platform/backups)
- [Ignition 8.3 Store and Forward](https://docs.inductiveautomation.com/docs/8.3/platform/store-and-forward)
- [Ignition 8.3 SQL Historian provider](https://docs.inductiveautomation.com/docs/8.3/ignition-modules/tag-historian/tag-history-providers#sql-historian)
