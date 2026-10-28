---
name: ignition-gateway-ops
description: Configure and troubleshoot Inductive Automation Ignition Gateway and Designer resources, including database connections, SQL Historian, tags and transaction groups. Use for Ignition commissioning or runtime faults; simulator completeness tests use ignition-simulator-validation.
---

Work from the installed Ignition version and the user's current scope. Keep configuration changes small and verify their runtime effect. This skill supplies operating knowledge, not authorization to contact equipment or change access.

## Start from current state

Read the repository handoff/current checklist. For AC12 PLC or tag mappings, read `.context/plc/INDEX.md` first; exported values and comments do not prove live state or grant permission. Identify the gateway edition/version, active project/provider, trial state and exact resources before editing. Preserve unrelated projects.

Use a capable connector/API before UI automation. Use the available browser API for Gateway pages and Computer Use for native Designer. Read that tool's current documentation and skill; do not substitute guessed internal endpoints or OS UI automation.

## Configure and prove

- Inspect existing resource settings before creation; resume completed work instead of duplicating it.
- Database: verify the intended endpoint/port, driver, schema, writer identity and TLS policy. A TCP success alone does not prove JDBC authentication or certificate validation. Prove the saved connection is Valid and perform a bounded operation through that connection.
- Historian: prove actual persisted tag samples in addition to its Running badge. Inspect Store and Forward status, pending/quarantined/dropped points and relevant logs when delivery stalls.
- Transaction groups: explicitly review direction, insert/update action, trigger/startup policy, reset, both handshakes and Store and Forward bypass. Trigger reset/handshakes may write even in an otherwise database-oriented group. Save the project and verify runtime behavior.
- Timestamp policy: inspect actual column types and gateway/database timezones. Separate source observation, group capture and server ingestion times. Test a known instant before reporting latency.

Read [references/ignition-83.md](references/ignition-83.md) for 8.3 tag JSON, filesystem scans, Swing/JCEF controls, export details and the observed historian initialization fault. Read only the relevant section.

## Track the workflow

Keep a concise execution log in the project's established format: resource/action, observed result, evidence path, failure/root cause, corrective action and remaining acceptance criteria. Record failed approaches once so later sessions do not repeat them. Keep secrets in the user's approved credential location; source-controlled logs/configuration references contain no secret values.

After a mutation, verify both persisted settings and the relevant runtime result. Distinguish planned, staged, loaded, running and proven. A green page badge, static export or passing helper proves only its own scope. Update the handoff/checklist with verified facts and unresolved limitations.
