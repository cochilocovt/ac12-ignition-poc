# Ignition 8.3 operating notes

Observed on Standard 8.3.10, build 2026100610, Windows. Recheck version-specific behavior before reuse.

## Gateway, Designer and native UI

Gateway browser authentication and Designer authentication are separate. Use the exact requested project; existing projects are not disposable. Designer communication mode controls console writes: a read-only RPC error may mean Designer is in Comm Read-Only, not that database grants are wrong. Select Comm Read/Write only when the authorized operation requires it; restore the prior mode afterward.

Swing Designer often exposes only its title bar in accessibility. Use a fresh screenshot and coordinates, then verify. Dialogs such as Edit group tag and Script Console are separate owned windows: locate them in the window inventory. A screenshot that shows another app is not the target workspace. Re-observe/activate through documented controls. Minimized-window recovery may require a human; do not repeatedly use stale handles or coordinates. JCEF text fields may need paste or replace-all; verify the visible input before submitting. Never append to an uninspected prefilled login field.

Save-project completion is separate from changing a control. Confirm the saved resource and Running/Disabled state. Group destination cells accept a typed database column name; expression items may initially target Read Only.

## Tag definitions and supported configuration scan

For imported tag JSON, use `sampleMode: "Periodic"`, not `historySampleMode`. History sampling/deadband settings belong on atomic tags. Tag event-script JSON stores the function **body** with appropriate indentation, not an additional `def valueChanged(...)` wrapper. Keep audit scripts separate from SQL logging so a second logger cannot hide transaction-group failure.

Observed local 8.3 layout:

```
data/config/resources/core/ignition/tag-definition/<provider>/<folder>/
  unary-resource.json
  tags.json
```

`tags.json` is an array of the folder's children. The resource manifest has scope G, version 1, files `["tags.json"]`, attributes.config `{}`. This differs from the import/export folder wrapper. Prefer normal tag import or documented `system.tag.configure`; if using documented external file configuration, create only the intended resource, preserve existing files and run Platform > System > Modes > Scan File System. A project-only scan does not load tag definitions. Verify loaded tag quality and persisted settings afterward.

## Programmable Device Simulator

Use the installed Programmable Device Simulator, not obsolete Generic Simulator UI instructions. Its instructions CSV uses Time Interval, Browse Path, Value Source, Data Type. On the tested build, raw Quick Client values from functions could be fractional despite an Int64 declaration. Verify the resulting tag data types/values instead of assuming CSV types guarantee them. A 1-second base-rate ramp from 0 to 1,000,000 over 2,000,000 intervals produced about one integer tag increment every two seconds in the bounded test. Do not infer the simulator never wraps or resets.

## Historian initialization failure

Observed: provider Running, but Store and Forward Storage Only and no history rows. The decisive log was:

```
IllegalArgumentException: There is already a scheduled task for
taghistorydatasourcesink.prune_task[clouddb/cloudhistorian]
Initialization of tag history datasource sink has failed!
```

For this POC, disabling **Data Pruning** on the affected provider reinitialized the sink and restored buffered delivery. This is an observed workaround, not a universal retention recommendation. Preserve queued data, inspect logs first and record that pruning is disabled. Do not clear buffers or alter vendor historian tables to make the status green. The subsequent cloud outage recovered automatically; a gateway restart was not used for that test.

## Exports and defaults

Observed SQL Bridge resource: `data/projects/<project>/com.inductiveautomation.sqlbridge/transaction-groups/<group>/data.bin`. The file was gzip-compressed XML. Read-only decompression provides an inspectable configuration reference; preserve the original resource.json/data.bin pair for restoration. Missing XML properties mean serializer/default behavior, not false. Review defaults in Designer and record them alongside explicit properties. Avoid exporting the whole Gateway backup into Git: it may include credentials or secret material.

## Trial reset

The Reset Trial button appears after natural expiry. A restart is not proof of a reset. `gwcmd -t` is a thread dump, not a trial command. Capture expiry state, click the actual Reset Trial control, verify a fresh timer and resumed source/logging, and quantify any acquisition gap. Do not modify clocks or internal licensing data to accelerate the test.

## Primary references

- [Programmable Device Simulator](https://docs.inductiveautomation.com/docs/8.3/ignition-modules/opc-ua/opc-ua-drivers/programmable-device-simulator)
- [Tag properties](https://docs.inductiveautomation.com/docs/8.3/platform/tags/tag-properties)
- [system.tag.configure](https://docs.inductiveautomation.com/docs/8.3/appendix/scripting-functions/system-tag/system-tag-configure)
- [Gateway deployment modes and scans](https://docs.inductiveautomation.com/docs/8.3/platform/gateway/web-interface/platform/gateway-deployment-modes)
- [Transaction groups](https://docs.inductiveautomation.com/docs/8.3/ignition-modules/sql-bridge-transaction-groups)
- [Store and Forward](https://docs.inductiveautomation.com/docs/8.3/platform/store-and-forward)
- [Licensing and activation](https://docs.inductiveautomation.com/docs/8.3/platform/licensing-and-activation)
