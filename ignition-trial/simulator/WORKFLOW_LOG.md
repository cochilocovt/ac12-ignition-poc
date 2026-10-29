# Workflow log

Purpose: retain the workflow and its evidence so later sessions can resume without repeating failed approaches. Runtime facts belong in [SIMULATOR_EXECUTION.md](../SIMULATOR_EXECUTION.md); this log records how they were obtained. No credential values are stored here.

| Stage | Action / evidence | Outcome / lesson |
|---|---|---|
| Source context | Read PLC cache INDEX and current checklist | Offline PLC facts are context only; this execution uses SIM resources exclusively |
| Connection | Saved JDBC verify-full and Supabase CA; actual Valid/delivery check | TCP/TLS probes alone were not treated as JDBC proof |
| Project | Created AC12_POC; preserved ostomy_bag | Distinct simulator project/provider identified before changes |
| Simulator | Programmable Simulator CSV; Quick Client and typed-tag verification | Raw function values were fractional; Int8 tag observations supplied the integer counter contract |
| Tags | Correct sampleMode and event body JSON; supported filesystem scan; Good values and ledger | Staged files were not counted as loaded; project scan is different from configuration scan |
| Designer recovery | Minimized instance could not be restored; user restored/opened chooser, then existing project reopened | Re-inventory owned windows and avoid stale handles; foreground screenshots must show the target app |
| Historian fault | Running badge but no SQL samples; relevant log showed duplicate pruning task | Disabled pruning on this provider; sink resumed without clearing queues or changing vendor tables |
| Cycle group | Standard, 250 ms, OPC→DB insert, counter value-change, reset/handshakes/bypass off | Saved project and runtime writes were verified; default settings captured in UI as well as exported XML |
| Test-table metadata | Migration owner/SET ROLE errors; Designer read-only RPC; executed additive DDL through CloudDB after mode change | Existing writer owned the table; no account/role access expanded; only named test table altered |
| Outage | Scoped Java→pooler:5432 firewall helper, armed start signal, automatic finally cleanup | 301.145-second real path interruption; independent ledger continued and backlog grew |
| Recovery | Source vs DB bounded snapshots, historian query, SF screenshots | All 151 acquired cycles persisted once; cycle backlog delivered within 7.5 s; history retained; quarantine/dropped zero |
| Time semantics | Actual SQL types/UTC session/local JVM verified against epoch milliseconds | Source observation, group capture and server ingestion reported separately |
| Skills | Created/installed two focused skills; both passed quick_validate; independent read-only forward-testing | Review exposed helper epoch/timestamp/quality false positives; checks and help contract were strengthened and tested; installed files match Git sources |
| Trial | Natural expiry observed on 2026-10-28; source/cycle logging stopped at 3190; user paused dry-run work | Separate user-requested Playwright auto-reset on 2026-10-29 verified a fresh 2:00:00 window; the original D7 gap report/D8 finalization remain open |
| Finalization | Pending trial result, shutdown, idle buffer proof and final exports | Do not mark full section D complete before these pass |

## Separate trial scheduler request — 2026-10-29

User confirmed `gambino` and stopping when the Gateway service stops. Implemented `../trial-autoreset/` with an initial login/reset if expired, two-hour sleeps, a fresh short-lived headless browser per run, and a Windows SCM event listener. The browser stays closed between runs. A direct process-exit wait was denied for the SYSTEM service; an SCM subscription worked without administrator access. Five tests and an actual login/reset passed. Credentials/runtime logs remain outside Git. This separate scheduler request does not resume or complete the paused simulator dry-run goal.
