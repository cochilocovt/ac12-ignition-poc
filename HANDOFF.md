# Handoff: AC12 PLC to Cloud Database POC

Read this first in any new Claude session. Then open `ignition-trial/POC_PLAN.md`, which is the step-by-step checklist.

Last updated: 2026-10-26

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
| Database host | **Neon** (free plan) recommended | Plain Postgres over IPv4 with TLS. Supabase also works, but its free tier needs the *Session pooler* host because the direct host is IPv6-only. |
| Ignition edition | **Standard** (2-hour trial, can be reset) | **Not Maker.** Maker is licensed for personal, non-commercial use only, and this is a company machine. |
| Write access | **Strictly read-only** | All 2,755 PLC tags have External Access = Read/Write, so Ignition's `readOnly` is the only protection. |
| ignition-mcp ([WhiskeyHouse/ignition-mcp](https://github.com/WhiskeyHouse/ignition-mcp)) | **Not used for the POC** | Needs Ignition 8.3+, the `ign` CLI, WebDev and Python 3.11. It exposes `tags_write` and `script_run`, and has no client authentication. It's a young project (about 39 stars, no releases). Possibly useful later, on a dev gateway only. |

## Where things stand

- [x] Tag database pulled out of the `.ACD` file. No Studio 5000 was needed (see Tools below).
- [x] 65 trial tags picked, and the Ignition import JSON built.
- [x] Step-by-step POC plan written (`ignition-trial/POC_PLAN.md`).
- [~] **Phase 1 (Install Ignition)** was started on the **first laptop**. The setup wizard was mistakenly on **Maker Edition**, and the user was told to go back or reset the gateway to **Standard**. The service was restarted (gateway reported RUNNING), but **whether the edition is now Standard has not been checked**.
- [ ] Phases 0, 2–8 not started.
- **The user is moving to another laptop.** Ignition has to be installed there, starting Phase 1 again. Choose **Standard** at the edition step and keep the default ports 8088 / 8043 / 8060.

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
| Health | `CELL_TIMING_BIT_1000`, which flips every second; if it stops changing, the data is stale |

## Ignition setup assumptions (the import JSON depends on these)

- Device name: **`AC12_PLC`** exactly, using the Allen-Bradley Logix Driver with hostname = the PLC's IP.
- Imported tag folder: `AC12/{State,Production,Product,Rejects,Process,Health}`.
- OPC paths look like `ns=1;s=[AC12_PLC]CELL_CYCLES`. Every tag has `readOnly: true`.
- Database connection: `CloudDB`, URL `jdbc:postgresql://<host>:5432/ac12?sslmode=require`, user `ignition_writer`.
- Historian: `CloudHistorian`.
- Transaction group: `AC12_CycleLog`, writing to table `ac12_cycle_log`. It's triggered when `CELL_CYCLES` changes, so it writes one row per machine cycle.
- Verification SQL (queries A–E) is in `POC_PLAN.md`.

## Repo layout

```
HANDOFF.md                         this file
README.md                          short overview
NEW_1PC_PROGRAM_10_09_2026.ACD     PLC program (customer's / machine builder's; keep the repo PRIVATE)
ignition-trial/
  POC_PLAN.md                      step-by-step checklist, pass criteria, SQL, test log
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
- The laptop's Ethernet adapter must have a static IP and **no default gateway**. Internet goes over Wi-Fi. No Internet Connection Sharing or bridging between the two.
- Restarting the Ignition Windows service needs admin rights. From a normal shell, `Restart-Service Ignition` fails with "Cannot open Ignition service". Run it through an elevated (UAC) prompt.
- To reset the gateway back to the setup wizard (for example to change the edition), run `gwcmd.bat --reset` from the Ignition install folder as admin, then restart the service.
- Ignition 8.3 menu names in the plan haven't been checked against the live UI. Adjust them if they differ.
- `t_stamp` in the transaction group table is written in the laptop's local time.

## Next steps

1. On the new laptop, install Ignition 8.3 with the **Standard** edition. Follow POC_PLAN Phase 1.
2. Phase 0 approvals in parallel: the PLC's IP, a laptop IP and a switch port, IT/OT approval for outbound TCP 5432, and confirming the program version.
3. Phase 2: create the Neon database. Phase 3: connect Ignition to it. Phase 4: dry run with the simulator.
4. Then go to the machine (Phases 5–8).
