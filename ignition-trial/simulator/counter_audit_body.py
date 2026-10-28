# Body of the SIM Counter valueChanged event. The import helper adds indentation.
# This is an independent acquisition ledger, not a second SQL logging path.
if str(tagPath) != "[default]SIM_TEST/Counter":
    return

from java.util import TimeZone

run_value = system.tag.readBlocking(["[default]SIM_TEST/RunId"])[0]
previous_counter = None
previous_sample = None
if previousValue is not None:
    if previousValue.value is not None:
        previous_counter = int(previousValue.value)
    previous_sample = system.date.toMillis(previousValue.timestamp)

counter = None
if currentValue.value is not None:
    counter = int(currentValue.value)

entry = {
    "run_id": str(run_value.value),
    "counter": counter,
    "previous_counter": previous_counter,
    "sample_at_ms": system.date.toMillis(currentValue.timestamp),
    "previous_sample_at_ms": previous_sample,
    "observed_at_ms": system.date.toMillis(system.date.now()),
    "quality_code": int(currentValue.quality.getCode()),
    "is_good": bool(currentValue.quality.isGood()),
    "initial_change": bool(initialChange),
    "missed_events": bool(missedEvents),
    "gateway_timezone": TimeZone.getDefault().getID()
}
system.file.writeFile(
    "C:/ignite/data/ac12-poc-sim/acquisition.jsonl",
    system.util.jsonEncode(entry) + "\n",
    True
)
