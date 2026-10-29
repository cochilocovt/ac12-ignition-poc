# Ignition trial auto-reset

Double-click **Start.cmd** when starting your Ignition trial session. It signs into the local Standard Gateway using the existing protected credential reference. If the trial is already expired, it resets it once to start a new window. Otherwise the first scheduled attempt is **two hours after this login**. Each subsequent attempt is two hours after the previous verified reset (or completed attempt if a manual reset kept it active).

The JavaScript controller sleeps between deadlines. It opens a separate headless Chrome browser only for startup and the two-hour runs, closes it after each run, and never checks the Gateway webpage in between. At a run, it clicks only the visible **Reset Trial** button and verifies a fresh two-hour timer. It does not change clocks or licensing files. Because the button appears after expiry, a short interruption while signing in/resetting is possible.

It stops automatically when the **Ignition Gateway Windows service process stops**, as requested. Closing Designer or a Chrome tab alone does not stop that service. Double-click **Stop.cmd** to stop this worker while leaving the Gateway running. Start it again for a new Gateway session; no Windows startup task or Codex scheduled automation is installed.

## Local runtime

- Script: `trial-autoreset.cjs` (Playwright 1.62.1, installed Google Chrome).
- Start/stop PowerShell wrappers use this laptop's bundled Node.js/Playwright. Their runtime paths can be overridden with `-NodeExecutable` and `-NodeModules` when moving laptops.
- Credentials are read only from `%USERPROFILE%\.codex\private\ac12-ignition-poc\credentials.local.json`, under `ignition.gateway_and_designer_administrator`. No password is stored in this repository or command-line arguments.
- Runtime status/logs/screenshots are local: `%USERPROFILE%\.codex\private\ac12-ignition-poc\trial-autoreset\`. `status.json` reports the next run in UTC; `events.jsonl` records logins/resets/stops without secrets.
- A service-state listener subscribes to Windows Service Control Manager events; it does not repeatedly query Ignition. A stop-file filesystem event can interrupt the two-hour wait immediately. A protected SYSTEM process handle is not required.
- A single-instance lock prevents duplicate workers. Authentication or reset-verification failure stops the worker with `needs_attention`; it does not repeatedly submit incorrect credentials.
- Restart the worker if you want to align a new schedule after manually starting/resetting a trial. The script cannot infer a login made earlier in a different browser without watching that browser.

Run checks with `node --test trial-autoreset.test.cjs`. Browser execution is explicit: `node trial-autoreset.cjs <private-runtime.json>`; normally use the supplied launcher.

References: [Playwright browser launch](https://playwright.dev/docs/api/class-browsertype#browser-type-launch), [role locators](https://playwright.dev/docs/locators), [Windows event subscription](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.eventing.reader.eventlogwatcher), [Ignition trial behavior](https://docs.inductiveautomation.com/docs/8.3/platform/licensing-and-activation).
