# Supabase execution record

Verified 2026-10-28 (Asia/Calcutta). Source: the user's connected Supabase plugin, project dashboard parameters, and a credential-free connection test from this laptop.

## Completed database work

- Project `ac12-poc` (`yvjbawzwjnilwuddaikj`) is ACTIVE_HEALTHY in `ap-northeast-2`, in the existing VEEMAP Utd. Free organization.
- PostgreSQL 17.11 uses database `postgres`. `ac12` is the private schema, not a second database.
- Migration `20261028054156_prepare_ac12_ignition_writer` created the separate LOGIN role and schema. See [applied setup SQL](sql/prepare_supabase_writer.sql).
- `ignition_writer` owns `ac12`, can CONNECT and create its own tables/partitions/sequences there, and has no superuser, database-creation, role-creation, replication, or RLS-bypass attributes. It cannot create objects in `public` or assume `postgres`.
- PUBLIC, `anon`, and `authenticated` lack schema USAGE. No API-role grant was added. The Data API's exposed-schema setting was not changed.
- CREATE TABLE, identity-sequence allocation, INSERT, UPDATE, SELECT, DELETE, and DROP were tested under `SET LOCAL ROLE ignition_writer`. The disposable probe and sequence were removed. No ingestion table has been created.
- Writer defaults are `search_path=ac12` and `TimeZone=UTC`. A known UTC instant converted correctly to Asia/Calcutta.
- The temporary membership used for schema ownership was revoked. Supabase's bootstrap admin membership remains with SET=false and INHERIT=false, as documented by Supabase.
- Security and performance advisors returned no findings after the change.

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
| Password | Configured under explicit user authorization; gateway entry pending; never record its value in this repository |
| Client SSL setting | User-locked `sslmode=require`; actual JDBC configuration remains pending |
| Pool size | 15 per database/role combination |
| Maximum pooler clients | 200 |
| Compute | Nano |
| PostgreSQL max_connections | 60 |

PowerShell `Test-NetConnection` to this host on 5432 returned True. Only the known cloud endpoint was tested.

The initial system-trust TLS probe failed with UntrustedRoot. Retesting with the public Supabase CA linked by this project's dashboard passed certificate-chain and hostname verification over TLS 1.3 (TLS_AES_256_GCM_SHA384). This proves this laptop can validate the endpoint with that CA; it does not prove JDBC trust or password authentication.

Public CA: [supabase-prod-ca-2021.crt](certificates/supabase-prod-ca-2021.crt). SHA-256: `700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7`. Source: [project-dashboard certificate link](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt).

Reusable credential-free probe: [check_supabase_tls.py](../tools/check_supabase_tls.py). Supply `--host` with the Session pooler hostname above and `--ca` with the public certificate path. It only accepts Supabase pooler hostnames and uses port 5432 with certificate and hostname verification enabled.

Server-side SSL enforcement is currently off. The client must require TLS. No enforcement setting or trust store was changed. The plan's stronger JDBC `verify-full` check remains open; `require` alone does not verify the server's identity.

## Capacity, retention and time

The existing plan is Free; no subscription or add-on was changed. Published limits checked on 2026-10-28: 500 MB database, shared CPU/500 MB RAM, 5 GB egress plus 5 GB cached egress, and two active projects. Free projects may pause after one week of inactivity. The observed database size was 10,917,555 bytes before ingestion.

No POC retention/deletion schedule was invented. Size growth and the required retention period must be measured once Ignition creates the historian/cycle tables. Free projects need their own exports; the paid-plan backup retention guarantees are not an acceptance claim for this project.

UTC instants are the intended sample/ingestion policy. Writer sessions default to UTC, and display conversion to Asia/Calcutta was tested. Actual historian and transaction-table column types, Ignition timestamp semantics, and sample-to-ingest latency are still unverified.

## Remaining work and dependencies

| Plan item | Status |
|---|---|
| C1 | Complete: project, region, plan/capacity and connection limits recorded |
| C2 | Complete: role/schema, permission tests and password configuration; external authentication remains in C4 |
| C3 | Session pooler fields recorded; private password-manager/gateway entry pending |
| C4 | DNS/TCP and credential-free TLS passed; password login through the pooler and table creation from that authenticated session pending |
| C5 | CA/hostname validation passed in the Python probe; installed JDBC trust/configuration pending |
| C6 | UTC role setting/conversion passed; actual ingestion table types and timestamp semantics pending |
| D1-D2 | Ignition CloudDB, CloudHistorian, disk buffering and quarantine verification pending; the Supabase plugin cannot configure gateway resources |
| D4-D6 | No simulator/historian tables or records exist yet, so ingestion and outage reconciliation cannot pass |
| G5-G7, I3 | Actual cycle schema, quality columns, counter epochs and sample/ingest timestamps do not yet exist; bounded production validation remains pending |

No PLC or machine-network connection, ping, scan or write was performed. Live PLC-dependent tasks remain outside the authorized work.

## Credential status and next checkpoint

The role was initially created without a password. On 2026-10-28 the user explicitly authorized setting its password through the Supabase plugin, and the credential update succeeded. The value is not recorded in project files or migration history. External writer authentication remains untested. The next authentication check must use the separate writer login, not the administrator or plugin session.

The local gateway currently requires administrator sign-in. The database writer credential is separate from the Ignition administrator credential. CloudDB and CloudHistorian configuration must continue after that sign-in; no gateway configuration was changed in this step.

See [verification SQL](sql/verify_supabase_writer.sql) and [machine-readable evidence](supabase-verification.json). Catalog and SET ROLE tests are not proof of an external password login.

## Sources

- [Supabase role-membership ownership fix](https://supabase.com/kb/troubleshooting/cant-revoke-a-role-membership-granted-by-supabase_admin)
- [Postgres roles](https://supabase.com/docs/guides/database/postgres/roles)
- [Connection methods](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [TLS enforcement and certificate verification](https://supabase.com/docs/guides/platform/ssl-enforcement)
- [Current plan limits](https://supabase.com/pricing)
- [Backup scope and Free-plan exports](https://supabase.com/docs/guides/platform/backups)
