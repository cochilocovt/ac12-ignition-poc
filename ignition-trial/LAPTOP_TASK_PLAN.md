# AC12: execution plan for this laptop

Prepared: 2026-10-26 (Asia/Calcutta). Baseline repository commit: `87bba29b70aa735f534568f36d2ed7e91e655223`.

Simulator execution update: 2026-10-28. The user subsequently authorized section D, superseding the earlier Phase 3 stop. `CloudDB` uses verified JDBC TLS, and both SQL Bridge cycle rows and historian samples reach Supabase. The five-minute cloud-only outage retained all 151 acquired cycles without duplicates. D7 trial reset and D8 final shutdown remain open. This execution concerns the local simulator; real-machine work has not started. See [SIMULATOR_EXECUTION.md](SIMULATOR_EXECUTION.md) for current evidence; [SUPABASE_EXECUTION.md](SUPABASE_EXECUTION.md) retains the earlier commissioning record. Passwords remain excluded from project files.

Goal: acquire live AC12 machine data through Ignition, send it to cloud Postgres, and demonstrate read-only operation, useful cycle records, and recovery from a cloud outage.

This is the current task checklist. It updates the starting point in [POC_PLAN.md](POC_PLAN.md): Ignition and Designer are already running on the laptop that will connect to the machine. Installation is complete enough to begin verification; edition, runtime module health, PLC connectivity, and cloud configuration still need checking. The original plan remains useful background, but follow this checklist where the two differ.

## 1. Current position

| Item | Evidence / status | Implication |
|---|---|---|
| Repository | Cloned locally on `main`; baseline commit above | Source files and PLC program are available |
| Context | README, HANDOFF, original POC plan, tag exports, and generator reviewed | Existing Postgres architecture retained |
| Ignition | Windows service Running, automatic startup; gateway HTTP 200 at `http://127.0.0.1:8088/` | Verify the current gateway rather than reinstall |
| Version and location | Core JARs identify 8.3.10; service installation at `C:\ignite` | Confirm displayed build in the gateway before configuration |
| Designer | User reports it running; local Designer runtime/cache present | Confirm selected gateway and intended project |
| Required packages | Logix Driver, OPC-UA, SQL Bridge, Historian Core, SQL Historian packages present; Perspective also present | Runtime health and trial/license state remain unverified |
| Existing project | `ostomy_bag` directory observed | Identify its purpose before creating or choosing `AC12_POC` |
| Tag import | 65 atomic tags, six folders, all 65 `readOnly: true`, all target `AC12_PLC`; CSV contains 65 distinct PLC paths | Use prepared assets; audit again after import |
| Tag scheduling | Import has no explicit `tagGroup` settings | Configure and verify polling rates explicitly |
| Wired networking | No Ethernet adapter appeared in the initial Windows adapter inventory | Identify/connect built-in Ethernet or a USB Ethernet adapter |
| Other networking | Wi-Fi and Tailscale active; current Wi-Fi subnet `172.20.10.0/28` | Check routes and subnet overlap when PLC subnet is known |
| Tooling | Git works; `gh` unavailable; no usable `python`/`py` on PATH | Existing assets can be imported without installing either tool |
| PLC and cloud | Not connected or tested in this planning session | IP, running-program match, cloud account and database status remain open |

The `.ACD` is a customer machine program. Keep this repository private. Gateway backups, database credentials, and raw production captures belong in approved private storage rather than Git.

## 2. Target configuration

```text
AC12 CompactLogix 5380
  -> approved machine switch port
  -> laptop Ethernet, assigned static IPv4, no default gateway
  -> Ignition Logix Driver / OPC UA / read-only AC12 tags
  -> cycle transaction group + SQL Historian + local store-and-forward
  -> laptop Wi-Fi / TLS
  -> Supabase Postgres through the Session pooler on TCP 5432
```

| Resource | Planned value |
|---|---|
| Gateway | Existing gateway on this laptop, `http://localhost:8088` |
| Edition | Standard; verify existing configuration |
| Project | `AC12_POC` if a dedicated project is needed; reconcile existing `ostomy_bag` first |
| Device | `AC12_PLC` exactly |
| Driver | Allen-Bradley Logix Driver, TCP 44818 |
| Controller | From handoff: `RFCBM_1PC_KAS_AC12`, CompactLogix 5380, firmware 38.11, slot 0; confirm live |
| Tag import | `trial_tags_ignition.json`, root `AC12` in the selected tag provider |
| Tag counts | State 20; Production 9; Product 4; Rejects 19; Process 11; Health 2 |
| Database | Supabase database `postgres`, private schema `ac12`; connection `CloudDB`; login `ignition_writer.<project-ref>` through the Session pooler |
| Historian | SQL provider `CloudHistorian` using `CloudDB` |
| Cycle log | Standard transaction group `AC12_CycleLog`; table `ac12_cycle_log` |
| Simulator | Separate `SIM_TEST` tags, `SIM_CycleLog`, and `sim_cycle_log` |

The modern Logix module is the intended driver for this controller generation. Its OPC UA dependency must also be running. See the official [driver list](https://www.docs.inductiveautomation.com/docs/8.3/getting-started/modules-overview/core-modules/opc-ua-module/driver-modules) and [Logix connection settings](https://www.docs.inductiveautomation.com/docs/8.3/ignition-modules/opc-ua/opc-ua-drivers/allen-bradley-ethernet/connecting-to-logix).

## 3. Work order, ownership, and estimates

Estimates are hands-on working time after prerequisites are available, excluding procurement, access waits, troubleshooting, and the deliberate trial-expiry test. Implementation means the person configuring Ignition with the laptop owner present; Controls means the plant controls/maintenance contact.

| Phase | Work | Owner | Dependency | Estimate |
|---|---|---|---|---|
| A | Preserve and verify existing gateway | Implementation + laptop owner | None | 30-45 min |
| B | Confirm machine/network details and wired hardware | Controls + IT/OT + laptop owner | Can run beside A/C | 20-40 min |
| C | Provision/verify cloud database | DB owner + IT/OT | Cloud account/access | 20-40 min |
| D | Connect database and prove simulator buffering | Implementation | A + C | 45-75 min |
| E | Prepare read-only AC12 tags and logging | Implementation | A; D before enabling logging | 30-60 min |
| F | Connect and validate live PLC values | Controls + Implementation | A/B/D/E gates passed | 30-60 min |
| G | Validate cycle capture and data meaning | Implementation + Controls | F | 30-60 min |
| H | Test failures and recovery | Implementation + operator | G; agreed test window | 30-45 min plus trial test |
| I | Soak, measure, export, and review | Implementation + operator | G/H | 90-110 min + 20-30 min review |

Expect roughly one working day of configuration and observation if hardware, access, and network details are ready. Reserve extra time if trial expiry must be observed separately. Phases A, B, and C are the useful parallel workstreams.

## A. Preserve and verify this gateway

- [ ] A1. Open the existing gateway and record displayed Ignition version/build, gateway name, edition, active trial/license state, and trial time remaining. Confirm Standard edition before company-machine use.
- [ ] A2. Export a gateway backup and relevant project/tag exports before imports or edits. Save them in approved private storage and record their locations and timestamp. Check that backup files exist and have nonzero size.
- [ ] A3. Verify Logix Driver, OPC UA, SQL Bridge, Historian Core, and SQL Historian are running without dependency or licensing errors. PostgreSQL JDBC support must be available. Package presence alone does not pass this task. SQL Historian also requires Historian Core: [module documentation](https://docs.inductiveautomation.com/docs/8.3/getting-started/modules-overview/core-modules/sql-historian-module).
- [ ] A4. Confirm Designer is connected to this same gateway. Identify whether `ostomy_bag` is the intended POC project or existing work; select/create the POC project accordingly. Inspect existing devices, providers, database connections, groups, and scripts for name collisions or duplicate collection.
- [ ] A5. Choose the tag provider and record full paths such as `[default]AC12/Production/CELL_CYCLES`. Projects do not isolate gateway-wide tag/provider/device resources.
- [ ] A6. Verify the Windows clock, timezone, sleep and hibernate behavior, power supply, and available local disk space. Keep the laptop awake during acquisition and backlog draining.
- [ ] A7. Locate Reset Trial and record the procedure. Schedule clean measurement windows shorter than the remaining trial time. A gateway factory reset is not a routine setup step; if the edition is wrong, preserve the backup before resolving it.

**Gate A:** backup/export copies and their recovery procedure are recorded; correct gateway/project/provider identified; Standard edition and required runtime modules confirmed.

## B. Resolve machine and network prerequisites

- [ ] B1. Record PLC IPv4 address, subnet mask, controller identity/firmware, and connection path with Controls. Use the controller display or existing HMI connection settings; do not guess addresses or scan the plant subnet.
- [ ] B2. Confirm the running program corresponds to `NEW_1PC_PROGRAM_10_09_2026.ACD`. The handoff reports a 2026-05-29 save date despite the filename; document any mismatch before relying on tag semantics.
- [ ] B3. Identify/connect the laptop Ethernet NIC or USB Ethernet adapter and verify Windows detects it. Record adapter name/MAC, cable, and the approved free machine switch port. Preserve the DLR ring; do not disturb either PLC ring cable.
- [ ] B4. Obtain an assigned unused laptop IPv4 address and mask from Controls/IT. A failed ping does not establish that an address is free.
- [ ] B5. Confirm the existing plan's plant authorization for simultaneous OT Ethernet and internet Wi-Fi, outbound TCP 5432, and the proposed observation/failure-test window. Record the operator/Controls contact.
- [ ] B6. Plan Ethernet static IPv4 with no default gateway. Verify no network bridge, Internet Connection Sharing, IP forwarding, or VPN subnet route will relay or misroute machine traffic. A blank default gateway alone does not disable forwarding.
- [ ] B7. Compare the actual PLC subnet against Wi-Fi and Tailscale routes. Resolve conflicts before plugging in; preserve internet access through the intended interface.
- [ ] B8. Agree stop conditions and who can disconnect the laptop's own test cable. Get a baseline for HMI responsiveness, normal machine operation, and available PLC communication diagnostics.

**Gate B:** confirmed wired interface, switch port, assigned IP, PLC address/program identity, workable routes, and the required plant access arrangements.

## C. Prepare the cloud database

- [x] C1. Verify the agreed Supabase project and its current limits. `ac12-poc` is ACTIVE_HEALTHY in the human-selected `ap-northeast-2` region, on the existing Free plan. Database `postgres`; private schema `ac12`; Nano compute; 60 database connections; pool size 15 per user/database and 200 pooler clients. Published storage/egress/pause/backup limits and the observed database size are recorded in [SUPABASE_EXECUTION.md](SUPABASE_EXECUTION.md). Retention sizing still depends on measured ingestion growth.
- [x] C2. Create/verify a separate `ignition_writer` login. Confirm its actual privileges and grant only what this isolated POC needs: database CONNECT, schema USAGE/CREATE for automatic tables/partitions, and access to any pre-created tables/sequences. Do not assume a role is restricted simply because it has a separate name.
  - Role/schema creation and DDL/DML/identity-sequence tests passed. The writer owns only its private schema, lacks privileged role attributes, and cannot assume `postgres` or create in `public`. Temporary setup membership was revoked. The password was configured through the Supabase plugin under explicit user authorization; its value is not recorded. External password authentication remains tracked in C4.
- [x] C3. Record the selected **Session pooler** hostname, port 5432, database, and role. The verified fields are in [SUPABASE_EXECUTION.md](SUPABASE_EXECUTION.md): database `postgres`, schema `ac12`, username `ignition_writer.yvjbawzwjnilwuddaikj`. The password is saved as an Embedded Secret in CloudDB under explicit user authorization. The user removed the connection-string restriction. Credentials and complete connection strings are excluded from project files and captures.
- [x] C4. Check DNS and outbound TCP 5432 from this laptop to that known host, then verify actual authentication and table creation as `ignition_writer`. A TCP success or SQL-editor login as the database owner is insufficient.
  - DNS/TCP and the credential-free TLS probe passed. CloudDB now reports VALID; two writer backend sessions were observed. CloudHistorian automatically created six metadata tables in `ac12`, all owned by `ignition_writer`, confirming authenticated client DDL. Initial SET ROLE tests are recorded separately.
- [x] C5. Establish a TLS configuration with certificate/hostname verification supported by the installed JDBC driver and its trust configuration. CloudDB now uses `sslmode=verify-full` and the public Supabase CA through `sslrootcert`; its saved settings, Valid connection and actual ingestion passed. This supersedes the earlier require-only state under the subsequent authorization. See [SIMULATOR_EXECUTION.md](SIMULATOR_EXECUTION.md) and [pgJDBC SSL documentation](https://jdbc.postgresql.org/documentation/ssl/).
- [x] C6. Timestamp policy demonstrated for simulator measurements: source and group capture epoch milliseconds, separate server `ingested_at` timestamptz, DB session UTC, gateway Asia/Calcutta. Actual `t_stamp` is timestamp without time zone and matches group epoch time when interpreted in the gateway zone (within 3 ms). Historian t_stamp is epoch milliseconds; partition boundaries use the gateway month. Clock synchronization accuracy was not independently measured; group-capture latency and source-observation delay are reported separately in the execution record.

**Gate C:** writer-role authentication, schema/table permissions, verified TLS, and timestamp convention demonstrated.

**Current Gate C status:** writer authentication/DDL, JDBC certificate/hostname verification and simulator measurement timestamp checks passed. No production measurements are claimed.

## D. Prove the database path using simulated data

- [x] D1. PostgreSQL `CloudDB` uses the verified Supabase **Session pooler**, port 5432, database `postgres`, username `ignition_writer.<project-ref>`, Embedded Secret and verified TLS (C5). Actual cycle and history delivery passed. The direct endpoint and transaction pooler on 6543 were not used.
- [x] D2. SQL Historian `CloudHistorian` uses `CloudDB`. Store and Forward is operational, policy ALL; forward rate 1,000 ms, memory-to-disk threshold 30,000 ms or 10,000 items, batch 10,000, maintenance limits 0 (unlimited). **Pruning is now disabled** to resolve a demonstrated duplicate-pruning-task sink initialization fault; one-month partitioning remains. Both logging paths recovered automatically after the cloud interruption; no queues were cleared. See the execution record.
- [x] D3. Local Programmable Device Simulator `SIM` and `[default]SIM_TEST` counter/Boolean/analog tags are loaded and Good. Typed Int8 counter is monotonic over the bounded test; raw OPC function typing was separately checked. CSV/tag exports and acquisition ledger evidence are saved.
- [x] D4. `SIM_CycleLog` Standard group is saved/running: 250 ms, CloudDB, insert new row, OPC-to-DB, Counter value-change trigger, startup suppression on, reset and both handshakes off, Store and Forward bypass off. Screenshots resolve defaults omitted from XML. Cycle rows and history on three tags reach Postgres with quality 192; no OPC/tag writes or failed group executions observed.
- [x] D5. Scoped Gateway-Java-to-Supabase:5432 interruption ran for 301.145 seconds with automatic exact-rule removal. Local acquisition continued; observed pending points grew 3→105→231, then returned to ordinary ongoing-ingestion depth 3. Acquired outage rows arrived after restoration; final idle-zero check remains part of D8.
- [x] D6. Counter epoch 1429→1580 reconciled to 151 acquired Good events and 151 distinct Good rows, zero missing/unexpected/duplicate records, zero missed-event flags. Original group-capture sample times remained distinct from post-recovery ingestion; source-to-capture delay was 432–1,040 ms. Historian retained 298 distinct Good samples/tag during interruption; quarantine/dropped were zero. Normal group-capture-to-ingestion median/p95/max was 1.341/1.387/1.588 seconds (390 samples). Queries, raw snapshots and reconciliation are in `simulator/evidence/`.
- [ ] D7. Practise a trial reset and verify the simulator resumes. Record any acquisition gap instead of expecting trial expiry to be lossless.
- [ ] D8. Export the successful simulator settings as a configuration reference, then disable simulator logging/device resources when no longer needed.

**Gate D:** both logging paths work, the simulated internet outage loses no acquired records, backlog drains, and there are no unresolved quarantine/schema errors. [Store and Forward documentation](https://docs.inductiveautomation.com/docs/8.3/platform/store-and-forward) describes buffering and quarantine behavior.

## E. Prepare read-only machine collection

- [ ] E1. Import `trial_tags_ignition.json` into the selected provider using a reviewed collision policy. Retain the `AC12` folder and device name. Bad quality is expected before connection; leave real history and `AC12_CycleLog` disabled during setup. Before the first live device connection, enable only the small initial tag subset listed in F4 so the remaining subscriptions can be introduced gradually.
- [ ] E2. Export/review the imported configuration: exactly 65 intended tags, `readOnly: true` on every atomic tag, correct types, OPC server, paths, and scope. Check the program-scoped `Program:_01_MAIN_DIAL.INDEX_COUNT.ACC`, counter `.ACC` members, strings, and `CELL_CYCLE_TIME` members against the browser when online.
- [ ] E3. Define named tag groups. Measure minimum machine cycle time and heartbeat pulse width with Controls before choosing final rates. Candidate starting rates are 1,000 ms for slow values and 250-500 ms for cycle/health observations only if appropriate for PLC load and signal timing. Both the cycle-counter acquisition and transaction-group evaluation must be comfortably faster than the shortest cycle; a one-second group is not automatically adequate. Prevent heartbeat aliasing by observing its actual pulse width.
- [ ] E4. Configure `AC12_CycleLog` explicitly, then keep it disabled until F passes. Use this review checklist:

  | Setting | Required result |
  |---|---|
  | Type and destination | Standard group; `CloudDB`; `ac12_cycle_log` |
  | Table action | Insert a new row on each accepted trigger |
  | Update mode / item direction | OPC/Tag to DB only, at group and applicable item levels |
  | Trigger | `AC12/Production/CELL_CYCLES`, active on value change |
  | PLC writebacks | Trigger reset OFF; success handshake OFF; failure handshake OFF |
  | Buffering | Bypass Store and Forward OFF |
  | Payload | 43 tags across Production, Product, Rejects, and Process |
  | Context | Machine ID, run ID/reset epoch, sample time, deterministic row ID, quality; document actual column mapping |
  | Startup/reconnect | Deliberately handle first evaluation and unchanged counters; verify no false cycle or duplicate |
  | Bad quality | Reject invalid triggers; record quality and flag/null invalid fields under the verified group settings; do not label stale cached values as valid |

  Trigger resets and handshakes can write back to tags even in an otherwise database-oriented group. Verify the exported configuration without trying a write against the PLC. See [transaction group behavior](https://docs.inductiveautomation.com/docs/8.3/ignition-modules/sql-bridge-transaction-groups/understanding-transaction-groups).

- [ ] E5. Configure State/Health history on individual atomic tags using `CloudHistorian`. Select sample mode/deadband/minimum and maximum storage intervals explicitly; preserve relevant transitions and quality changes. Historian rows are separate from cycle rows.
- [ ] E6. Review existing POC scripts, bindings, groups, and external OPC access for potential writes. Tag `readOnly` is an application safeguard; it does not turn the PLC into a read-only device or cover every possible OPC access path. Add no push-button, password, recipe-write, reset, or handshake behavior.
- [ ] E7. Prepare an optional display showing values, tag quality, last successful sample, heartbeat activity, database status, and backlog. Any display controls must operate only on local POC resources.

**Gate E:** reviewed tag export and logging configuration show no PLC writes; sampling plan, column mapping, timestamp/quality policy, and startup behavior are explicit.

## F. Connect to the machine and validate live values

- [ ] F1. During the agreed window, set the approved Ethernet address/mask, verify routes and forwarding state, and connect only to the assigned switch port. Confirm Wi-Fi internet is still available.
- [ ] F2. Test only the known PLC host using ICMP if allowed and TCP 44818. A blocked ping alone is not proof of failure; the Logix session is the functional check.
- [ ] F3. Create/verify `AC12_PLC` with the Allen-Bradley Logix Driver, confirmed hostname and connection path/slot. Start with normal driver settings; change concurrency only for a diagnosed reason.
- [ ] F4. Begin with the prepared small set of tags: cycle count, mode, SKU, a temperature, and heartbeat. Verify connection, quality, HMI responsiveness, and diagnostics before gradually enabling the remaining subscriptions.
- [ ] F5. Validate all 65 intended tags or document and resolve exclusions. Correct paths from live browsing; maintain Read Only on every correction.
- [ ] F6. Record at least ten paired HMI/Ignition checks: cycle count, SKU, mode, representative reject counters, temperatures, and pressure. Record sampling times and tolerances so changing values can be compared fairly.
- [ ] F7. Confirm units and meaning: temperature in degrees C, pressure tags in PSI versus bar, cycle-time scale, runtime scale, counter reset behavior, and SKU format. Determine when each value updates relative to `CELL_CYCLES`.
- [ ] F8. Verify heartbeat and PLC timestamp behavior while the machine is running and stopped. Establish what constitutes stale data using quality plus last observed change; a healthy connection alone is insufficient.
- [ ] F9. Ask Controls whether `CELL_DATA_COLLECTION` provides a documented customer data contract. Browse/read only if useful and allowed; do not expand the POC until array size, layout, units, and update timing are understood.

**Gate F:** expected tags are Good, HMI comparisons meet agreed tolerances, live controller identity matches expectations, and communication load is acceptable to Controls/operator.

## G. Prove the cycle records are usable

- [ ] G1. Record run ID, exact start time, initial counter, reset epoch, recipe/SKU, and normal machine state. Start an uninterrupted measurement window with ample trial time remaining, then enable `AC12_CycleLog` and State/Health history.
- [ ] G2. Compare consecutive observed cycle counters with database rows during the fastest normal operation available. If counters jump by more than one, quantify the missing observations and diagnose acquisition/group rates or load. Do not manufacture rows for unobserved cycles.
- [ ] G3. Validate value alignment. Independently subscribed tags are not an atomic PLC snapshot; verify cycle time, rejects, and product fields refer to the intended cycle. If alignment is insufficient, report the limitation and revisit the read strategy or documented customer array with Controls.
- [ ] G4. Verify quality/error behavior by reviewing live diagnostics and the simulator tests. Distinguish machine stop, stale data, bad quality, and cloud delay in any display/report.
- [ ] G5. Implement bounded validation queries using the actual schema: arrival/recent rows, distinct cycle counts, duplicate counters, counter gaps, reset boundaries, reject-counter deltas, longest gaps, and sample-to-ingest latency. The original queries A-E are starting examples, not the acceptance calculation.
- [ ] G6. Define completeness for each continuous counter epoch. With baseline C0 recorded before the next cycle and endpoint C1, expected cycles are C1-C0; count distinct Good-quality rows in (C0,C1]. Sum epochs separately and report both end-to-end and uninterrupted-collection results. Account explicitly for restarts, duplicate startup rows, trial expiry, and PLC-link interruptions.
- [ ] G7. For reject counters, use ordered deltas and known reset events rather than max-minus-min across an entire run. Preserve machine/run/reset context. Report latency from verified sample time to database ingestion time, separately from backlog recovery delay.

**Gate G:** cycle completeness and snapshot alignment demonstrated within measured limits; the machine/HMI remains normal; no unresolved quality, duplicate, or timestamp defects.

## H. Test failures and recovery

Perform simulator tests first. At the machine, agree each interruption with the operator and disconnect only the laptop's own cable. Never interrupt the DLR ring, machine switch power, PLC, or HMI.

| Test | Procedure | Expected evidence |
|---|---|---|
| Internet outage | Disable only the internet path for ten minutes; leave PLC acquisition running; restore it | Store and Forward backlog grows then drains; all acquired rows retained with sample times; no unresolved quarantine or duplicates |
| PLC link outage | Disconnect laptop Ethernet for approximately two minutes, then restore | Quality/staleness becomes visible; recovery works; unobserved cycles are quantified as a source-data gap |
| Trial expiry | Use a separate simulator window first; if performed live, agree the interruption | Expiry behavior documented; trial reset restores collection; missing acquisition time is recorded |
| Gateway/laptop restart | Optional simulator test after baseline success and backup | Demonstrates retained disk-buffer recovery and startup duplicate policy; requires its own planned downtime |

- [ ] H1. Record counter/time, queue depth, disk use, and quality before/during/after each test.
- [ ] H2. Reconcile the ten-minute internet test to zero lost acquired cycle records; confirm automatic recovery or document any manual action.
- [ ] H3. Record PLC-link and trial-expiry gaps separately. Store and Forward can only resend data already acquired by Ignition; it cannot reconstruct missing PLC observations.
- [ ] H4. Inspect rejected/quarantined records and resolve causes before the soak run. Avoid deleting queued data to make status appear clean.

**Gate H:** cloud-outage recovery demonstrated; source acquisition gaps and recovery limits measured and disclosed.

## I. Soak, acceptance, rollback, and handoff

- [ ] I1. Run normal production for 90-110 minutes within a fresh two-hour trial window. Record initial/end counters and exact times. If a full two-hour observation is required, plan a reset before expiry and document its timing rather than contaminating the clean baseline.
- [ ] I2. Track driver response/overload/timeout diagnostics, bad-quality duration, HMI responsiveness, transaction errors, backlog, quarantine, disk space, and ingestion latency.
- [ ] I3. Wait for any backlog to drain, run the bounded queries, and save results plus HMI comparisons in approved private storage.
- [ ] I4. Complete the acceptance table below. Record failures and limitations as follow-up tasks; do not mark incomplete measurements as passed.
- [ ] I5. Export final project/tags/groups and gateway backup. Update this checklist and HANDOFF with actual settings, known limitations, evidence locations, and restart/recovery steps, excluding secrets.
- [ ] I6. Agree whether collection remains enabled. If ending the POC, disable only its transaction groups/history/device, allow acquired data to drain where practical, disconnect laptop Ethernet, and restore its previous adapter settings.
- [ ] I7. Review next-stage requirements: licensed gateway on a suitable always-on host, retention/capacity, monitoring and recovery ownership, maintainable tag/data contracts, and dashboards. MQTT remains a later option rather than a POC dependency.

| Acceptance item | Pass condition |
|---|---|
| Read-only operation | All imported PLC tags read-only; reviewed POC groups/scripts/bindings contain no PLC-write behavior; no test writes performed |
| Live correctness | At least ten HMI comparisons meet recorded type/unit/tolerance expectations |
| Completeness | At least 99% distinct valid cycles across agreed measurement epochs; startup, resets, duplicates, and source outages explicitly accounted for |
| Normal latency | Measured sample-to-ingest latency meets the original under-ten-second target; report median, p95, and maximum with documented clock semantics |
| Internet resilience | Ten-minute cloud outage loses zero acquired records; backlog drains; no unresolved quarantine |
| Source outage behavior | PLC-link/trial failures are detected and recover; irrecoverable observations are quantified |
| Operational impact | Operator/Controls accepts HMI/machine behavior and communication diagnostics |
| Reproducibility | Final exports, configuration record, test evidence, and recovery instructions available |

If machine/HMI behavior degrades, unexpected writes are identified, or communication load becomes unacceptable, stop the POC logging and disable the `AC12_PLC` device. If needed, disconnect the laptop's own Ethernet cable. Preserve diagnostics and coordinate any restart with Controls; do not change the PLC program, reset counters, or restore a whole gateway backup over unrelated work as an initial response.

**Gate I:** acceptance results and limitations are recorded, final backups/exports and evidence locations are available, and continued collection or POC shutdown has a named owner.

## 4. Immediate next actions

1. Export the existing gateway backup and verify Standard edition plus module runtime state.
2. Identify/connect the wired Ethernet adapter and obtain the PLC IP/mask, assigned laptop IP, and approved switch port.
3. Reconcile `ostomy_bag` with the intended POC project and tag provider.
4. Confirm the cloud account/database, then prove `CloudDB` and simulator buffering.
5. Complete the read-only configuration review before connecting and enabling live collection.

## 5. Execution record template

| Task / test | Date/time + timezone | Person | Start/end counters | Quality / row / queue evidence | Result / follow-up |
|---|---|---|---|---|---|
| | | | | | |

Original planning session (2026-10-26): clone, context review, static tag audit, read-only local readiness checks, and this plan. Supabase execution on 2026-10-28 is recorded in [SUPABASE_EXECUTION.md](SUPABASE_EXECUTION.md); it includes the applied schema/role migration, cloud-only connectivity checks, valid CloudDB, running CloudHistorian and operational buffering. Work stopped at the authorized Phase 3 endpoint. PLC and machine-network contact remains prohibited. Ingestion, outage and live measurement tasks are not marked complete.
