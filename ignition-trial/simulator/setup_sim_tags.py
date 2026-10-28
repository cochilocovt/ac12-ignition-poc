"""Run once in the AC12_POC Designer Script Console; touches SIM_TEST only."""
from java.io import File
from java.lang import Thread
from java.util import TimeZone, UUID

if system.util.getProjectName() != "AC12_POC":
    raise ValueError("Open AC12_POC before running this simulator setup")
if system.tag.exists("[default]SIM_TEST"):
    raise ValueError("SIM_TEST already exists; inspect it before any reconfiguration")

source = "C:/Users/PRERN/OneDrive/Documents/ChatGPT/Ignition/ac12-ignition-poc/ignition-trial/simulator"
configuration = system.util.jsonDecode(system.file.readFileAsString(source + "/sim_tags.json"))
folder = configuration["tags"][0]
run_id = "sim-" + str(UUID.randomUUID())
audit_body = system.file.readFileAsString(source + "/counter_audit_body.py")

for tag_config in folder["tags"]:
    if tag_config["name"] == "RunId":
        tag_config["value"] = run_id
    if tag_config["name"] == "Counter":
        tag_config["eventScripts"] = [{
            "eventid": "valueChanged",
            "script": "\n".join("\t" + line for line in audit_body.splitlines()) + "\n"
        }]
    if tag_config.get("valueSource") == "opc":
        if not tag_config["opcItemPath"].startswith("ns=1;s=[SIM]"):
            raise ValueError("Only the local SIM device may be configured")

audit_dir = File("C:/ignite/data/ac12-poc-sim")
audit_dir.mkdirs()
if not audit_dir.isDirectory():
    raise IOError("Cannot create the simulator acquisition evidence directory")

results = system.tag.configure("[default]", [folder], "a")
if not all(result.isGood() for result in results):
    raise ValueError("Simulator configuration returned: " + str(results))

Thread.sleep(2500)
names = ["Counter", "Boolean", "Analog", "RunId", "SourceGood"]
values = system.tag.readBlocking(["[default]SIM_TEST/" + name for name in names])
proof_values = []
for name, value in zip(names, values):
    proof_values.append({
        "name": name,
        "value": str(value.value),
        "runtime_type": str(type(value.value)),
        "quality_code": int(value.quality.getCode()),
        "is_good": bool(value.quality.isGood()),
        "sample_at_ms": system.date.toMillis(value.timestamp)
    })

proof = {
    "project": "AC12_POC",
    "run_id": run_id,
    "observed_at_ms": system.date.toMillis(system.date.now()),
    "designer_timezone": TimeZone.getDefault().getID(),
    "values": proof_values,
    "history_provider": "CloudHistorian",
    "audit_file": "C:/ignite/data/ac12-poc-sim/acquisition.jsonl"
}
File(source + "/evidence").mkdirs()
system.file.writeFile(source + "/evidence/setup-result.json", system.util.jsonEncode(proof, 2))
print(system.util.jsonEncode(proof, 2))
if not all(value.quality.isGood() for value in values):
    raise ValueError("Tags were created but have not all reached Good quality")
if float(values[0].value) != int(values[0].value):
    raise ValueError("Counter is not an integer after Int8 conversion")
