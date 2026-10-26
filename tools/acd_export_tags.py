"""Export every tag (with description) from a Studio 5000 / RSLogix 5000 .ACD file to CSV.

The .ACD is a text header followed by gzip-compressed sections. One section is a
UTF-16 XML document (<LogixTagInfo>) holding all data types, controller tags and
program tags with their descriptions. No Studio 5000 install is needed.

Usage: python -I tools/acd_export_tags.py <file.ACD> <out.csv>
"""
import csv
import re
import sys
import zlib
import xml.etree.ElementTree as ET


def sections(data):
    for m in re.finditer(b'\x1f\x8b\x08', data):
        o = m.start()
        flg, p = data[o + 3], o + 10
        if flg & 4:
            p += 2 + int.from_bytes(data[p:p + 2], 'little')
        if flg & 8:
            p = data.index(b'\0', p) + 1
        try:
            yield zlib.decompressobj(-15).decompress(data[p:])
        except zlib.error:
            continue


def tag_info_xml(data):
    for raw in sections(data):
        if raw.startswith(b'\xff\xfe'):
            text = raw.decode('utf-16')
            if '<LogixTagInfo' in text[:300] and 'ProjectTemplate' not in text[:300]:
                return text.replace('encoding="UTF-16"', 'encoding="UTF-8"', 1)
    sys.exit('No LogixTagInfo section found in this ACD file')


def desc(e):
    d = e.find('Description')
    return (d.text or '').strip() if d is not None else ''


def main(acd, out):
    root = ET.fromstring(tag_info_xml(open(acd, 'rb').read()).encode('utf-8'))
    rows = [('Controller', t.get('Name'), t.get('DataType'), t.get('ExtAcc'), desc(t))
            for t in root.find('Tags')]
    for p in root.find('Programs'):
        for t in (p.find('Tags') if p.find('Tags') is not None else []):
            rows.append((p.get('Name'), f"Program:{p.get('Name')}.{t.get('Name')}",
                         t.get('DataType'), t.get('ExtAcc'), desc(t)))
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Scope', 'IgnitionPath', 'DataType', 'ExternalAccess', 'Description'])
        w.writerows(rows)
    print(f'{root.get("Name")}: {len(rows)} tags written to {out}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
