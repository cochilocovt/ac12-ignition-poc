# AC12 Bag Machine: PLC to Cloud Database POC

**Current laptop update (2026-10-26):** Ignition and Designer are already running. Use [LAPTOP_TASK_PLAN.md](LAPTOP_TASK_PLAN.md) as the current execution checklist. It updates installation status, module verification, networking, read-only logging settings, scan rates, timestamps, and acceptance calculations. The text below is the original plan and includes assumptions corrected in that checklist.

**Goal:** prove that live data from the AC12 machine (CompactLogix 5380) can flow **read-only** through Ignition on this laptop into a cloud Postgres database, survive network drops, and be queried for cycles, rejects and temperatures.

```
PLC (EtherNet/IP, port 44818)
  -> laptop Ethernet (static IP, no gateway)
  -> Ignition 8.3 trial (Logix driver, 65 read-only tags, Transaction Group + SQL Historian, store-and-forward)
  -> laptop Wi-Fi -> internet (TLS, port 5432)
  -> Neon Postgres (cloud)
  -> SQL editor / Grafana / Power BI
```

**Files in this folder**
- `trial_tags_ignition.json`: 65 tags ready to import into Ignition (all `readOnly`, device name `AC12_PLC`)
- `trial_tags.csv`: the same 65 tags in a readable list
- `all_plc_tags.csv`: all 2,755 PLC tags with descriptions

**Ground rules (every phase)**
- Never write to the PLC. Every PLC tag allows external writes, so Ignition's read-only setting is the only protection.
- Any tag you add by dragging from the OPC browser starts read/write. Set **Read Only = true** on it before saving.
- No buttons, scripts or bindings that write.
- Never plug the laptop into a PLC port. The PLC is in DLR ring mode, so use a machine **switch** port.
- The trial stops every 2 hours. Click **Reset Trial** on the gateway web page to start it again.

---

## Phase 0: Information and approvals (before going to the machine)

- [ ] PLC IP address and subnet mask. The 5380's front display scrolls its IP, or check the PLC connection settings in the EA9 HMI.
- [ ] A free IP address on the machine subnet for the laptop. Ask controls/maintenance, and ping it first to confirm nothing answers.
- [ ] A free port on a machine network switch, and an Ethernet cable (or a USB-Ethernet adapter if the laptop has no port).
- [ ] IT/OT approval for the laptop to sit on the machine network and the internet (Wi-Fi) at the same time, with outbound TCP **5432** allowed.
- [ ] Production and maintenance told, and a time window agreed.
- [ ] Ask the controls engineer whether the running PLC program matches `NEW_1PC_PROGRAM_10_09_2026.ACD`. The file was last saved 2026-05-29 (v38.01).
- [ ] Admin rights on the laptop.

**Done when:** all of the above are answered and you have written permission for the network connection.

---

## Phase 1: Install Ignition (at your desk, ~30 min)

- [ ] 1.1 Check the installer is genuine: right-click it > Properties > Digital Signatures should show Inductive Automation. Download it only from inductiveautomation.com.
- [ ] 1.2 Run the installer as administrator. Choose all modules, or a custom install that includes at least:
  - Allen-Bradley Driver
  - OPC UA
  - SQL Bridge (Transaction Groups)
  - SQL Historian
  - Perspective (optional, for a quick screen)
- [ ] 1.3 Install as a Windows service and let it start.
- [ ] 1.4 Commission the gateway at `http://localhost:8088`:
  - Edition: **Standard**
  - Accept the license.
  - Create an admin user. Save the password in a password manager.
  - Keep the default ports (8088 / 8043 / 8060).
- [ ] 1.5 Find the trial banner and the **Reset Trial** button.
- [ ] 1.6 Download the **Designer Launcher** from the gateway home page, install it, add the gateway `localhost:8088`, and create a project called **AC12_POC**.

**Done when:** the gateway shows *Running* and Designer opens the AC12_POC project.

---

## Phase 2: Create the cloud database (~20 min)

Recommended: **Neon** (neon.tech). It has a free plan, plain Postgres, IPv4 and TLS. (Supabase also works, but on the free tier you must use its **Session pooler** host because the direct host is IPv6-only.)

- [ ] 2.1 Create a Neon account and a project called `ac12-poc`, in the region closest to the plant. Database name: `ac12`.
- [ ] 2.2 Create a role called `ignition_writer` with its own password. Don't reuse the owner account.
- [ ] 2.3 Copy the **direct (non-pooled)** host name. Ignition does its own connection pooling, so the pooled host isn't needed.
- [ ] 2.4 Test from the laptop in PowerShell. You should see `TcpTestSucceeded : True`:
  ```powershell
  Test-NetConnection <neon-host> -Port 5432
  ```
- [ ] 2.5 In the Neon SQL editor, make sure the role can create tables (Ignition creates them for you):
  ```sql
  GRANT USAGE, CREATE ON SCHEMA public TO ignition_writer;
  ```

**Done when:** the port test succeeds and you can log in to the Neon SQL editor.

---

## Phase 3: Connect Ignition to the database (~15 min)

- [ ] 3.1 Gateway > Connections > Databases > Create:
  - Driver: **PostgreSQL** (included with Ignition)
  - Name: `CloudDB`
  - Connect URL: `jdbc:postgresql://<neon-host>:5432/ac12?sslmode=require`
  - Username: `ignition_writer`, plus its password
- [ ] 3.2 The status should show **Valid**.
- [ ] 3.3 Check that store-and-forward is enabled for `CloudDB`, with a disk buffer. This keeps data on the laptop while the internet is down.
- [ ] 3.4 Create a **SQL Historian** provider called `CloudHistorian` that uses `CloudDB`.

**Done when:** `CloudDB` shows Valid and the historian provider is created.

---

## Phase 4: Dry run with a simulator (at your desk, ~45 min)

This proves the database path before you go near the machine.

- [ ] 4.1 Gateway > Connections > Devices > Create > **Generic Simulator**, named `SIM`.
- [ ] 4.2 In Designer, drag 3–4 SIM tags (a ramp, a random value, a counter) into a folder called `SIM_TEST`.
- [ ] 4.3 Turn on History for those tags with provider `CloudHistorian`. After a few minutes, check that rows appear in Neon.
- [ ] 4.4 Create a transaction group `SIM_CycleLog`:
  - Type: Standard group
  - Table: `sim_cycle_log`
  - Trigger: the counter tag, *on change*
  - Items: the 3–4 SIM tags
  - Enable it, then check that rows arrive in Neon.
- [ ] 4.5 Practise the internet-drop test:
  1. Turn Wi-Fi off for 5 minutes.
  2. Watch the store-and-forward buffer count go up on the gateway status page.
  3. Turn Wi-Fi back on.
  4. Check that the rows arrive with their original timestamps.
- [ ] 4.6 Practise a trial reset.
- [ ] 4.7 Set up the real tags in advance. In Designer > Tag Browser > Import Tags, choose `trial_tags_ignition.json`. The tags will show **Bad quality**. That's expected, because the `AC12_PLC` device doesn't exist yet.
- [ ] 4.8 Build the real transaction group `AC12_CycleLog` now, and leave it **disabled**:
  - Table: `ac12_cycle_log`
  - Trigger: `AC12/Production/CELL_CYCLES`, on change
  - Items: every tag in the `Production`, `Product`, `Rejects` and `Process` folders
- [ ] 4.9 Turn on History (`CloudHistorian`) for the `State` and `Health` folders. Leave it off for now if you like; you'll enable it in Phase 6.
- [ ] 4.10 Delete or disable the SIM device and SIM_CycleLog when you've finished.

**Done when:** simulator data lands in Neon, and it survives a Wi-Fi drop with no gaps.

---

## Phase 5: Connect to the PLC (at the machine, ~30 min)

- [ ] 5.1 Set the laptop's Ethernet adapter to a static IP on the machine subnet and **leave the default gateway blank**. This keeps internet traffic on Wi-Fi and stops the laptop routing between the two networks. Keep Wi-Fi connected. Do not turn on Internet Connection Sharing or bridging.
- [ ] 5.2 Plug into the machine switch, then check the connection:
  ```powershell
  ping <PLC-IP>
  Test-NetConnection <PLC-IP> -Port 44818
  ```
- [ ] 5.3 Gateway > Devices > Create > **Allen-Bradley Logix Driver**:
  - Name: exactly `AC12_PLC`
  - Hostname: the PLC's IP
  - Save. The status should show **Connected**.
- [ ] 5.4 In Designer, the `AC12` tags should change to Good quality. For any that stay Bad, browse the device in the OPC browser, correct the path, and keep the tag Read Only.
- [ ] 5.5 Compare at least 10 values with the HMI screens and write them in the test log below: cycle count, SKU, preheat temperatures, a reject counter, auto/manual mode.
- [ ] 5.6 Watch `Health/CELL_TIMING_BIT_1000`. It should flip every second.

**Done when:** the device is Connected, the tags are Good, and the values match the HMI.

---

## Phase 6: Start sending to the cloud (~15 min)

- [ ] 6.1 Enable the `AC12_CycleLog` transaction group and turn on History for the State and Health tags.
- [ ] 6.2 In Neon, check that one row arrives per machine cycle (query A below).
- [ ] 6.3 Check the load on the PLC:
  - Watch the Logix driver diagnostics on the gateway status page. Response times should be stable and well under the 1 s tag rate.
  - Ask the operator whether the HMI feels normal.

**Done when:** rows arrive in the cloud within seconds of each cycle, and the machine and HMI behave as before.

---

## Phase 7: Failure tests (~45 min)

- [ ] 7.1 **Internet drop:** turn Wi-Fi off for 10 minutes, then back on. The backlog should upload with no missing cycles (query D).
- [ ] 7.2 **PLC link drop:** unplug Ethernet for 2 minutes. *Agree this with the operator first.* Ignition only reads, so the machine is unaffected, but don't unplug the wrong cable. The tags should go Bad. Note what the transaction group does. Plug back in and check it recovers on its own.
- [ ] 7.3 **Trial expiry:** note what happens at the 2-hour mark, reset the trial, and check that logging resumes.

---

## Phase 8: Soak run and review

- [ ] 8.1 Run one full 2-hour window during normal production.
- [ ] 8.2 Note `CELL_CYCLES` on the HMI at the start and the end, and compare with the database.
- [ ] 8.3 Run queries A–E and save the results.
- [ ] 8.4 Write up the results:
  - data completeness %
  - latency
  - disconnects
  - driver load
  - problems found
  - next steps: licensed gateway on an industrial PC, MQTT as a later second output, a dashboard

---

## Pass criteria

- Zero writes to the PLC. Every tag is Read Only.
- Values match the HMI (at least 10 spot checks).
- At least 99% of machine cycles logged, compared against the PLC cycle count.
- Data reaches the cloud within 10 seconds under normal conditions.
- A 10-minute internet drop loses no data.
- No visible change to the HMI or the machine. Driver response time stays stable.

---

## Verification queries (Neon SQL editor)

Ignition names the columns after the transaction group items, usually in lowercase. If yours differ, adjust the names. `t_stamp` is written in the **laptop's local time**.

```sql
-- A. Is data arriving?
SELECT count(*) AS rows_10min, max(t_stamp) AS latest
FROM ac12_cycle_log
WHERE t_stamp > now() - interval '10 minutes';

-- B. Cycles per hour and average cycle time
SELECT date_trunc('hour', t_stamp) AS hour,
       max(cell_cycles) - min(cell_cycles) AS cycles,
       round(avg(cell_cycle_time_machine_cycle)::numeric, 2) AS avg_cycle_s
FROM ac12_cycle_log
GROUP BY 1 ORDER BY 1;

-- C. Rejects during the run, by station (counter at end minus at start)
SELECT max(vision_reject_cnt)            - min(vision_reject_cnt)            AS vision,
       max(forming_pressure_reject_cnt)  - min(forming_pressure_reject_cnt)  AS forming_pressure,
       max(glue_open_time_reject_cnt)    - min(glue_open_time_reject_cnt)    AS glue_open_time,
       max(glue_out_pressure_reject_cnt) - min(glue_out_pressure_reject_cnt) AS glue_pressure,
       max(pnc_pressure_reject_cnt)      - min(pnc_pressure_reject_cnt)      AS pnc_pressure,
       max(preheat1_up_temp_reject_cnt)  - min(preheat1_up_temp_reject_cnt)  AS preheat1_upper_temp
FROM ac12_cycle_log
WHERE t_stamp > now() - interval '2 hours';

-- D. Missed cycles (gaps in the cycle counter)
SELECT coalesce(sum(cell_cycles - prev - 1), 0) AS missed_cycles
FROM (SELECT cell_cycles, lag(cell_cycles) OVER (ORDER BY t_stamp) AS prev
      FROM ac12_cycle_log) s
WHERE prev IS NOT NULL AND cell_cycles > prev + 1;

-- E. Longest gaps between rows (stops, outages)
SELECT t_stamp, t_stamp - lag(t_stamp) OVER (ORDER BY t_stamp) AS gap
FROM ac12_cycle_log
ORDER BY gap DESC NULLS LAST
LIMIT 10;
```

Notes:
- A reject counter can be reset by the operator in the middle of a run. If C shows negative or odd values, check the HMI "clear data" history.
- `CELL_CYCLES` counts "from start-up to present", so it resets when the PLC restarts. Allow for that in query D.

---

## Test log

| Time | Phase/step | What I did | Result / value seen | HMI value | OK? |
|------|------------|------------|---------------------|-----------|-----|
|      |            |            |                     |           |     |
