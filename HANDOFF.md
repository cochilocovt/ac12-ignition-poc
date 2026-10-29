# Handoff: AC12 PLC to Cloud Database POC

Read this first in any new session. Then open `ignition-trial/LAPTOP_TASK_PLAN.md`, the current execution checklist for this laptop. `ignition-trial/POC_PLAN.md` is the original setup plan; the current checklist updates its starting point and validation requirements.

Last updated: 2026-10-29

Trial scheduler update: 2026-10-29. The user requested a standalone Playwright auto-reset worker, confirmed the existing `gambino` account, and chose to stop it when the Gateway Windows service stops. Source and launchers are in `ignition-trial/trial-autoreset/`. It signs in at startup, resets an already-expired trial if needed, then sleeps two hours between browser runs. Initial login and a real reset to 2:00:00 passed; status/logs and credentials remain in protected local storage. Start.cmd begins a new session; Stop.cmd stops only the worker. The simulator dry-run goal remains paused/incomplete; this utility does not close its D7/D8 acceptance work.

## Goal

Run a proof of concept that sends live, **read-only** data from a fully automated bag machine into a cloud database:

- **Machine:** "AC12", a 1 PC rigid film convex bag machine.
- **PLC:** Allen-Bradley CompactLogix 5380.
- **HMI:** AutomationDirect C-more EA9-T15CL. It talks to the PLC directly and is used only to cross-check values.
- **Data path:** Ignition (free trial) on a laptop, writing into a cloud Postgres database.

## Decisions made

| Decision | Choice | Why |
|---|---|---|
| Cloud target | **Cloud database (Postgres)**, not MQTT | Fewer moving parts, the data can be queried with SQL straight away, and Ignition's store-and-forward covers internet drops. MQTT can be added later as a second output. |
| Database host | **Supabase**, existing `ac12-poc` Free project | Use the verified **Session pooler on 5432**. Database `postgres`, private schema `ac12`; the direct endpoint and transaction pooler on 6543 are excluded by the current execution instructions. |
| Ignition edition | **Standard** (2-hour trial, can be reset) | **Not Maker.** Maker is licensed for personal, non-commercial use only, and this is a company machine. |
| Write access | **Strictly read-only** | The exported PLC tags allow external writes. Keep imported tags `readOnly` and review transaction groups, scripts, bindings, and other OPC access for write behavior. |
| ignition-mcp ([WhiskeyHouse/ignition-mcp](https://github.com/WhiskeyHouse/ignition-mcp)) | **Not used for the POC** | Needs Ignition 8.3+, the `ign` CLI, WebDev and Python 3.11. It exposes `tags_write` and `script_run`, and has no client authentication. It's a young project (about 39 stars, no releases). Possibly useful later, on a dev gateway only. |

## Where things stand

- [x] Tag database pulled out of the `.ACD` file. No Studio 5000 was needed (see Tools below).
- [x] 65 trial tags picked, and the Ignition import JSON built.
- [x] Step-by-step POC plan written (`ignition-trial/POC_PLAN.md`).
- [x] Repository cloned onto the laptop that will connect to the PLC; baseline commit `87bba29b70aa735f534568f36d2ed7e91e655223`.
- [x] **Ignition and Designer are already running on this laptop**, per the user. Read-only checks confirmed the Ignition service Running and the local gateway responding at `http://localhost:8088`.
- [x] Local core JARs identify **8.3.10**, installed at **`C:\ignite`**. Required Logix Driver, OPC UA, SQL Bridge, Historian Core, and SQL Historian module packages are present.
- [x] Static import audit: 65 atomic tags, six folders, all `readOnly: true`, all target `AC12_PLC`. No explicit tag groups are supplied, so scan rates must be configured.
- [x] Detailed current-laptop task list written in `ignition-trial/LAPTOP_TASK_PLAN.md`.
- [x] Verified **Standard 8.3.10**, active trial, all 30 modules running, Windows service Running, configured default ports, and the original installer's valid Inductive Automation signature on 2026-10-28. Reset Trial appears in the banner after expiry.
- [x] Supabase `ac12-poc` is healthy; migration `20261028054156_prepare_ac12_ignition_writer` created the writer and private schema. Writer DDL/DML/identity-sequence tests passed; cloud Session-pooler TCP and certificate/hostname validation passed. See `ignition-trial/SUPABASE_EXECUTION.md` and `supabase-verification.json`.
- [x] Writer password configured through the Supabase plugin under explicit user authorization; its value is not recorded in project files. After the user removed the connection-string restriction, `CloudDB` was saved and verified **VALID**. `CloudHistorian` is an enabled SQL Historian using `CloudDB`, verified **RUNNING**. Store and Forward is **FULLY OPERATIONAL**, with the historian pipeline registered and pending/quarantined/dropped counts all zero. Six historian metadata tables were automatically created in `ac12`, owned by `ignition_writer`. See `ignition-trial/supabase-runtime-verification.json` and the execution record.
- [x] The user subsequently authorized the **simulator dry run (section D)**, superseding the earlier Phase 3 stop. JDBC now uses `sslmode=verify-full` with the public Supabase CA. Actual cycle and historian ingestion, timestamp semantics and a 301.145-second cloud-only interruption passed. All 151 acquired counter increments were delivered once; quarantine/dropped remained zero. See `ignition-trial/SIMULATOR_EXECUTION.md` for current evidence and the pruning workaround. Trial reset and final simulator shutdown remain open; no live-machine ingestion is claimed.
- [x] Created separate `AC12_POC` simulator project, default tag provider, `SIM_TEST` folder and `SIM_CycleLog` Standard group. Preserved the existing `ostomy_bag` project. Successful settings are exported in `ignition-trial/simulator/exports/successful/`.
- [x] User requested reusable Ignition skills and workflow tracking. Source-controlled skills live in `skills/ignition-gateway-ops/` and `skills/ignition-simulator-validation/`; execution workflow is in `ignition-trial/simulator/WORKFLOW_LOG.md`.
- [ ] Identify/connect the wired NIC or USB Ethernet adapter: no Ethernet adapter appeared in the initial Windows adapter inventory. Wi-Fi and Tailscale were active.
- [ ] PLC IP/subnet, assigned laptop IP, switch port, program correspondence, and live tests remain unverified. Current execution scope is the local simulator and cloud path; no PLC or machine-network connection, ping, scan or write was performed. Before PLC/tag work, read the workspace's `.context/plc/INDEX.md`, which supersedes conflicting older ACD assumptions below.

## Facts about the PLC (from the .ACD)

- Controller name `RFCBM_1PC_KAS_AC12`. Studio 5000 **v38.01**, firmware **38.11**, slot 0.
- **DLR (ring) mode is on.** Plug the laptop into a machine **switch** port, never a PLC port.
- The file's last save was **2026-05-29**, although the file name says 10_09_2026. Confirm with the controls engineer that it matches the program running in the PLC.
- 2,755 tags: 1,997 controller-scoped, the rest across 29 programs (`_00_CELL`, `_01_MAIN_DIAL`, … `_31_INKJET_PRINTING`, one per station). 2,570 have descriptions.
- Equipment seen in the tags:
  - Festo CMMT servo drives (`DRV19`, …)
  - Cognex InSight vision
  - 3 robots: R1 bag load, R2 barrier load, R3 bag offload
  - ASi safety
  - 5069 / 1732 I/O
- **Still unknown: the PLC's IP address.** It scrolls on the 5380's front display, or check the C-more HMI's PLC settings.
- Worth checking live: `CELL_DATA_COLLECTION` (DINT array, described as "data collection array for customer"). The machine builder may have set it up for exactly this purpose. Its size isn't known because the .ACD export gives no array dimensions.
- Never write these: any `*_PB` tag (HMI push buttons), `CELL_MANUAL_MODE_PASSWORD*`, or recipe tags.

## Key tags (all in `ignition-trial/trial_tags.csv`)

| Group | Tags |
|---|---|
| State | `CELL_STARTED`, `CELL_AUTO_ENABLED`, `CELL_KEY_AUTO_MODE`, `CELL_ALARMS_ACTIVE`, `CELL_ESTOP_PRESSED`, `CELL_SAFETY_DOOR_OPEN`, `R1/R2/R3_AUTO_MODE`, … |
| Production | `CELL_CYCLES` (cycles since PLC start-up; it resets when the PLC restarts), `CELL_CYCLE_TIME.MACHINE_CYCLE`, `CELL_CYCLE_TIME_AVG_10/100`, `CELL_RUNTIME_REAL` |
| Product | `CELL_PRODUCT_SKU_LOADED`, `CELL_BAG_TYPE_RECIPE_LOADED`, `CELL_BARRIER_TYPE_RECIPE_LOADED` |
| Rejects | 19 `*_REJECT_CNT.ACC` COUNTERs, one or more per station |
| Process | `PREHEAT1/2_UP/LOW_TOOL/BLOCK_TEMP_REAL` (°C), `GLUE_OUT_PRESSURE_REAL` (PSI), `GLUE_IN/OUT_PRESSURE_DISPLAY` (bar) |
| Health | `CELL_TIMING_BIT_1000`: verify its live waveform/pulse width and choose a suitable scan rate; assess staleness using quality and last observed change |

## Ignition setup assumptions (the import JSON depends on these)

- Device name: **`AC12_PLC`** exactly, using the Allen-Bradley Logix Driver with hostname = the PLC's IP.
- Imported tag folder: `AC12/{State,Production,Product,Rejects,Process,Health}`.
- OPC paths look like `ns=1;s=[AC12_PLC]CELL_CYCLES`. Every tag has `readOnly: true`.
- Database connection: `CloudDB` is **VALID**; Supabase Session pooler, port 5432, database `postgres`, private schema `ac12`, username `ignition_writer.<project-ref>`. The current user-locked client SSL setting is `sslmode=require`; actual JDBC certificate verification remains open. Separate nonsecret connection parameters and the public CA are in `ignition-trial/SUPABASE_EXECUTION.md`. The password is stored as an Embedded Secret in the gateway under explicit user authorization and is excluded from the repository.
- Historian: `CloudHistorian`.
- Transaction group: `AC12_CycleLog`, writing to table `ac12_cycle_log`. Trigger on observed changes of `CELL_CYCLES`; prove acquisition and group evaluation are fast enough before claiming one row per cycle. Configure OPC-to-DB inserts, disable trigger reset and both handshakes, and retain store-and-forward.
- Verification SQL (queries A–E) is in `POC_PLAN.md`. The current checklist adds bounded runs, reset handling, duplicate detection, quality checks, and timestamp/latency verification.

## Repo layout

```
HANDOFF.md                         this file
README.md                          short overview
NEW_1PC_PROGRAM_10_09_2026.ACD     PLC program (customer's / machine builder's; keep the repo PRIVATE)
ignition-trial/
  POC_PLAN.md                      step-by-step checklist, pass criteria, SQL, test log
  LAPTOP_TASK_PLAN.md              current laptop readiness, detailed tasks, gates, and acceptance
  all_plc_tags.csv                 all 2,755 tags: scope, Ignition path, type, access, description
  trial_tags.csv                   the 65 POC tags
  trial_tags_ignition.json         Ignition tag import file (Designer > Tag Browser > Import Tags)
tools/
  acd_export_tags.py               .ACD -> all_plc_tags.csv (Python standard library only)
  build_trial_tags.py              all_plc_tags.csv -> trial_tags.csv + trial_tags_ignition.json
```

Regenerate the outputs with:

```bash
python -I tools/acd_export_tags.py NEW_1PC_PROGRAM_10_09_2026.ACD ignition-trial/all_plc_tags.csv
python -I tools/build_trial_tags.py ignition-trial/all_plc_tags.csv ignition-trial
```

## Gotchas

- **The Ignition trial stops every 2 hours.** Click Reset Trial on the gateway web page. Plan each test window around it.
- Tags dragged from the OPC browser start as **read/write**. Set Read Only before saving.
- The laptop's Ethernet adapter must have an assigned static IP and **no default gateway**. Internet goes over Wi-Fi. Verify no Internet Connection Sharing, bridging, IP forwarding, or conflicting VPN routes; leaving the gateway blank alone does not disable forwarding.
- Restarting the Ignition Windows service needs admin rights. From a normal shell, `Restart-Service Ignition` fails with "Cannot open Ignition service". Run it through an elevated (UAC) prompt.
- To reset the gateway back to the setup wizard (for example to change the edition), run `gwcmd.bat --reset` from the Ignition install folder as admin, then restart the service.
- Ignition 8.3 menu names in the plan haven't been checked against the live UI. Adjust them if they differ.
- Verify the actual `t_stamp` column type and timezone behavior. Record sample time and ingestion time with an explicit UTC/display-time policy before measuring latency.
- Store-and-forward protects records already acquired during cloud outages. It cannot reconstruct cycle observations missed during a PLC-link outage or trial expiry.

## Next steps

1. Follow `LAPTOP_TASK_PLAN.md` Phase A: back up the existing gateway, verify Standard edition/module health, and reconcile the current Designer project/provider.
2. In parallel, resolve wired Ethernet hardware, PLC/subnet details, an assigned laptop IP and switch port, existing IT/OT authorization, and running-program correspondence (Phase B).
3. Confirm/provision cloud Postgres, configure `CloudDB`/`CloudHistorian`, and prove simulator logging plus buffering before live acquisition (Phases C–D).
4. Review all read-only settings and scan rates, then connect, validate values/cycle completeness, test recovery, and perform the soak run (Phases E–I).
