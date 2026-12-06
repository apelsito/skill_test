from hashlib import sha256

import json
from pathlib import Path
import resource
import sys
from time import perf_counter_ns, process_time_ns


def _cgroup_root():
    try:
        path = next(line.split(':', 2)[2].lstrip('/') for line in Path('/proc/self/cgroup').read_text().splitlines()
                    if line.startswith('0::'))
        root = Path('/sys/fs/cgroup')
        leaf = root / path
        return leaf if (leaf / 'cpu.stat').is_file() else root
    except (OSError, StopIteration):
        return None


def cpu_snapshot():
    group = _cgroup_root()
    if group is None:
        return {}
    try:
        return {key: int(value) for key, value in
                (line.split() for line in (group / 'cpu.stat').read_text().splitlines())}
    except (OSError, ValueError):
        return {}


def report(workload, clocks, cpu_before, bytes_on_disk, artifact, **details):
    wall_started, cpu_started = clocks
    data = artifact.read_bytes()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    values = {
        'workload': workload,
        'scriptWallSeconds': (perf_counter_ns() - wall_started) / 1_000_000_000,
        'scriptCpuSeconds': (process_time_ns() - cpu_started) / 1_000_000_000,
        'processPeakRSSBytes': peak if sys.platform == 'darwin' else peak * 1024,
        'workspaceBytes': bytes_on_disk,
        'artifactBytes': len(data),
        'artifactSHA256': sha256(data).hexdigest(),
        **details,
    }
    group = _cgroup_root()
    if group is not None:
        cpu_after = cpu_snapshot()
        for field, key in [('guestCpuUsageUsec', 'usage_usec'), ('guestThrottledUsec', 'throttled_usec'),
                           ('guestThrottledPeriods', 'nr_throttled')]:
            if key in cpu_after and key in cpu_before:
                values[field] = cpu_after[key] - cpu_before[key]
        for field, file in [('guestMemoryPeakBytes', 'memory.peak'), ('guestMemoryLimitBytes', 'memory.max')]:
            try:
                values[field] = int((group / file).read_text().strip())
            except (OSError, ValueError):
                pass
        try:
            for line in (group / 'memory.events').read_text().splitlines():
                key, count = line.split()
                if key in {'max', 'oom', 'oom_kill'}:
                    values['guestMemoryEvent_' + key] = int(count)
        except (OSError, ValueError):
            pass
    print('WORLD075_METRICS ' + json.dumps(values, sort_keys=True, separators=(',', ':')), flush=True)


from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
CONTENT_TYPES = 'http://schemas.openxmlformats.org/package/2006/content-types'
PKG_REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
OFFICE_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
TYPES = 'application/vnd.openxmlformats-officedocument.'
SPREADSHEET = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
WORD = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
SLIDES = 'http://schemas.openxmlformats.org/presentationml/2006/main'
DRAWING = 'http://schemas.openxmlformats.org/drawingml/2006/main'
CHART = 'http://schemas.openxmlformats.org/drawingml/2006/chart'


def content_types(overrides):
    rows = ''.join(f'<Override PartName="/{name}" ContentType="{kind}"/>' for name, kind in overrides.items())
    return (f'<Types xmlns="{CONTENT_TYPES}"><Default Extension="rels" ContentType='
            '"application/vnd.openxmlformats-package.relationships+xml"/>'
            f'<Default Extension="xml" ContentType="application/xml"/>{rows}</Types>')


def relationships(rows):
    values = ''.join(f'<Relationship Id="rId{index}" Type="{OFFICE_REL}{kind}" Target="{target}"/>'
                     for index, (kind, target) in enumerate(rows, start=1))
    return f'<Relationships xmlns="{PKG_REL}">{values}</Relationships>'


def write_package(path, entries):
    with ZipFile(path, 'w') as archive:
        for name, xml in entries.items():
            info = ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            info.external_attr = 0o600 << 16
            archive.writestr(info, (XML + xml).encode(), compress_type=ZIP_DEFLATED, compresslevel=6)


def sheet(rows):
    def row(number, values):
        cells = []
        for column, value in enumerate(values):
            coordinate = f'{chr(ord("A") + column)}{number}'
            if isinstance(value, str):
                cells.append(f'<c r="{coordinate}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
            else:
                cells.append(f'<c r="{coordinate}"><v>{value}</v></c>')
        return f'<row r="{number}">{"".join(cells)}</row>'

    body = ''.join(row(number, values) for number, values in enumerate(rows, start=1))
    return f'<worksheet xmlns="{SPREADSHEET}"><sheetData>{body}</sheetData></worksheet>'


def main():
    prior = cpu_snapshot()
    clocks = (perf_counter_ns(), process_time_ns())
    groups = ('central', 'coastal', 'north', 'south', 'west')
    rows = [((i % len(groups)), (i * 197 + 29) % 10000, i % 19 != 0) for i in range(50000)]
    summary = []
    for key, name in enumerate(groups):
        active = [amount for group, amount, included in rows if included and group == key]
        summary.append((name, len(active), sum(active), max(active), min(active)))
    raw = [('group', 'amount_cents', 'included')] + [(groups[group], amount, int(included))
                                                    for group, amount, included in rows]
    types = {
        'xl/workbook.xml': TYPES + 'spreadsheetml.sheet.main+xml',
        'xl/worksheets/sheet1.xml': TYPES + 'spreadsheetml.worksheet+xml',
        'xl/worksheets/sheet2.xml': TYPES + 'spreadsheetml.worksheet+xml',
    }
    entries = {
        '[Content_Types].xml': content_types(types),
        '_rels/.rels': relationships([('officeDocument', 'xl/workbook.xml')]),
        'xl/workbook.xml': (f'<workbook xmlns="{SPREADSHEET}" xmlns:r="{OFFICE_REL[:-1]}"><sheets>'
                            '<sheet name="Transactions" sheetId="1" r:id="rId1"/>'
                            '<sheet name="Summary" sheetId="2" r:id="rId2"/></sheets></workbook>'),
        'xl/_rels/workbook.xml.rels': relationships([('worksheet', 'worksheets/sheet1.xml'),
                                                   ('worksheet', 'worksheets/sheet2.xml')]),
        'xl/worksheets/sheet1.xml': sheet(raw),
        'xl/worksheets/sheet2.xml': sheet([('group', 'included', 'sum_cents', 'max_cents', 'min_cents'), *summary]),
    }
    output = Path('world075-analysis.xlsx')
    write_package(output, entries)
    report('xlsx', clocks, prior, output.stat().st_size, output, syntheticRows=len(rows), summaryGroups=len(summary))


if __name__ == '__main__':
    main()
