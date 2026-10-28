"""Export only simulator resources; excludes database secrets and unrelated projects."""
import argparse
import gzip
import json
import pathlib
import shutil
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--label', choices=['successful','after-trial','shutdown'], default='successful')
args = parser.parse_args()
DEST = HERE / "exports" / args.label
if DEST.exists():
    raise SystemExit('Snapshot already exists; preserve evidence instead of overwriting it: ' + str(DEST))
DEST.mkdir(parents=True)
group = pathlib.Path(r"C:\ignite\data\projects\AC12_POC\com.inductiveautomation.sqlbridge\transaction-groups\SIM_CycleLog")
xml_bytes = gzip.decompress((group / "data.bin").read_bytes())
assert b"AC12_PLC" not in xml_bytes
(DEST / "SIM_CycleLog.xml").write_bytes(xml_bytes)
shutil.copytree(group, DEST / "group-resource", dirs_exist_ok=True)
root = ET.fromstring(xml_bytes)
ids = {x.attrib["id"]: x for x in root.iter() if "id" in x.attrib}
def scalar(node):
    if node.tag in ('true','false'):
        return node.tag == 'true'
    if node.tag == "ref":
        return scalar(ids[node.text])
    if node.tag == "enum":
        return node.attrib["n"]
    return node.text
props = {}
group_map = root.find("./o/o-c[@m='setProperties']/o/o-c/o")
for entry in group_map.findall("./o-c[@m='put']"):
    name = scalar(entry[0])
    value = entry[1].find("./o-c[@m='setValue']")[0]
    if name != "CONFIGURED_ITEMS":
        props[name] = scalar(value)
(DEST / "group-explicit-properties.json").write_text(json.dumps(props, indent=2), encoding="utf-8")
tagpath = pathlib.Path(r"C:\ignite\data\config\resources\core\ignition\tag-definition\default\SIM_TEST\tags.json")
tags = json.loads(tagpath.read_text(encoding="utf-8-sig"))
assert len(tags) == 6 and all(t.get("readOnly") for t in tags if t.get("valueSource") == "opc")
(DEST / "sim_tags.json").write_text(json.dumps({"tags":[{"name":"SIM_TEST","tagType":"Folder","tags":tags}]},indent=2),encoding="utf-8")
device = pathlib.Path(r"C:\ignite\data\config\resources\core\com.inductiveautomation.opcua\device\SIM")
shutil.copyfile(device / "instructions.csv", DEST / "sim_program.csv")
shutil.copyfile(device / "config.json", DEST / "sim_device.json")
historian = pathlib.Path(r"C:\ignite\data\config\resources\core\com.inductiveautomation.historian\historian-provider\CloudHistorian\config.json")
shutil.copyfile(historian, DEST / "CloudHistorian.json")
print(json.dumps(props,indent=2))
