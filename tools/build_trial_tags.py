"""Build the curated trial tag list and Ignition tag-import JSON from all_plc_tags.csv.

Usage: python -I tools/build_trial_tags.py ignition-trial/all_plc_tags.csv ignition-trial
Edit SEL below to change which tags are included.
"""
import csv, json, sys
src, out = sys.argv[1], sys.argv[2]
rows = {r['IgnitionPath']: r for r in csv.DictReader(open(src, encoding='utf-8'))}
DEV = 'AC12_PLC'
TYPES = {'BOOL': 'Boolean', 'INT': 'Int2', 'DINT': 'Int4', 'REAL': 'Float4', 'STRING': 'String'}
# folder -> list of (ignition tag name, plc path, member or None)
SEL = {
 'State': ['CELL_STARTED','CELL_AUTO_ENABLED','CELL_KEY_AUTO_MODE','CELL_KEY_MAN_MODE','CELL_MANUAL_MODE',
           'CELL_STATUS','CELL_MESSAGE','CELL_ALARMS_ACTIVE','CELL_ALARM_RED_LIGHT','CELL_ESTOP_PRESSED',
           'CELL_SAFETY_DOOR_OPEN','CELL_PRESSURE_OK','CELL_COMM_READY','CELL_MULTIPLE_FAILURES',
           'CELL_EMPTY_ACTIVE','CELL_TOOL_CHANGE_MODE','CELL_SINGLE_PART_MODE_ACTIVE',
           'R1_AUTO_MODE','R2_AUTO_MODE','R3_AUTO_MODE'],
 'Production': ['CELL_CYCLES','CELL_CYCLE_CNT.ACC','CELL_CYCLE_TIME_AVG_10','CELL_CYCLE_TIME_AVG_100',
                'CELL_CYCLE_TIME.MACHINE_CYCLE','CELL_CYCLE_TIME.MAIN_DIAL','CELL_RUNTIME_REAL',
                'OFFLOAD_CONV_STACK_COUNT.ACC','Program:_01_MAIN_DIAL.INDEX_COUNT.ACC'],
 'Product': ['CELL_PRODUCT_SKU_LOADED','CELL_BAG_TYPE_RECIPE_LOADED','CELL_BARRIER_TYPE_RECIPE_LOADED','CELL_ID_NUM'],
 'Rejects': [f'{t}.ACC' for t in ['BAG_OFFLOAD_BAG_REJECT_CNT','BAG_OFFLOAD_BARRIER_REJECT_CNT',
            'BAG_OFFLOAD_BARRIER_VIS_REJECT_CNT','BAG_OFFLOAD_BARRIER_COR_REJECT_CNT','VISION_REJECT_CNT',
            'FORMING_PRESSURE_REJECT_CNT','FORMING_INC_CYCLE_REJECT_CNT','GLUE_OPEN_TIME_REJECT_CNT',
            'GLUE_OUT_PRESSURE_REJECT_CNT','GLUE_INC_CYCLE_REJECT_CNT','PNC_PRESSURE_REJECT_CNT',
            'PNC_OPEN_TIME_REJECT_CNT','PREHEAT1_UP_TEMP_REJECT_CNT','PREHEAT1_LOW_TEMP_REJECT_CNT',
            'PREHEAT2_UP_TEMP_REJECT_CNT','PREHEAT2_LOW_TEMP_REJECT_CNT','PRINT_INC_CYCLE_REJECT_CNT',
            'PUNCH_INC_CYCLE_REJECT_CNT','INKJET_PRINT_INC_CYCLE_REJECT_CNT']],
 'Process': ['PREHEAT1_UP_TOOL_TEMP_REAL','PREHEAT1_LOW_TOOL_TEMP_REAL','PREHEAT2_UP_TOOL_TEMP_REAL',
             'PREHEAT2_LOW_TOOL_TEMP_REAL','PREHEAT1_UP_BLOCK_TEMP_REAL','PREHEAT1_LOW_BLOCK_TEMP_REAL',
             'PREHEAT2_UP_BLOCK_TEMP_REAL','PREHEAT2_LOW_BLOCK_TEMP_REAL','GLUE_OUT_PRESSURE_REAL',
             'GLUE_IN_PRESSURE_DISPLAY','GLUE_OUT_PRESSURE_DISPLAY'],
 'Health': ['CELL_TIMING_BIT_1000','CELL_PLC_DATE_STAMP'],
}
MEMBER_TYPES = {'ACC': 'DINT', 'MACHINE_CYCLE': 'REAL', 'MAIN_DIAL': 'REAL'}
folders, flat, missing = [], [], []
for folder, paths in SEL.items():
    tags = []
    for p in paths:
        base, _, member = p.rpartition('.') if p.split('.')[-1] in MEMBER_TYPES else (p, '', '')
        r = rows.get(base)
        if not r: missing.append(p); continue
        plc_type = MEMBER_TYPES[member] if member else r['DataType']
        name = p.split('.', 1)[-1] if p.startswith('Program:') else p
        name = name.replace('.ACC', '').replace('.', '_')
        desc = ' '.join(r['Description'].split())
        tags.append({'name': name, 'tagType': 'AtomicTag', 'valueSource': 'opc',
                     'opcServer': 'Ignition OPC UA Server', 'opcItemPath': f'ns=1;s=[{DEV}]{p}',
                     'dataType': TYPES[plc_type], 'readOnly': True, 'documentation': desc})
        flat.append((folder, name, p, plc_type, desc))
    folders.append({'name': folder, 'tagType': 'Folder', 'tags': tags})
json.dump({'name': 'AC12', 'tagType': 'Folder', 'tags': folders}, open(f'{out}/trial_tags_ignition.json', 'w'), indent=2)
with open(f'{out}/trial_tags.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Folder', 'IgnitionName', 'PLCPath', 'PLCType', 'Description']); w.writerows(flat)
print('selected', len(flat), 'missing', missing)
