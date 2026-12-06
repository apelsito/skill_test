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


def paragraph(text, bold=False):
    style = '<w:rPr><w:b/><w:sz w:val="32"/></w:rPr>' if bold else ''
    return f'<w:p><w:r>{style}<w:t>{escape(text)}</w:t></w:r></w:p>'


def table(rows):
    def row(values):
        return '<w:tr>' + ''.join(f'<w:tc><w:tcPr><w:tcW w:w="2900" w:type="dxa"/></w:tcPr>{paragraph(value)}</w:tc>'
                                  for value in values) + '</w:tr>'
    return ('<w:tbl><w:tblPr><w:tblW w:w="8700" w:type="dxa"/></w:tblPr>'
            '<w:tblGrid><w:gridCol w:w="2900"/><w:gridCol w:w="2900"/><w:gridCol w:w="2900"/></w:tblGrid>'
            + ''.join(row(item) for item in rows) + '</w:tbl>')


def main():
    prior = cpu_snapshot()
    clocks = (perf_counter_ns(), process_time_ns())
    title = 'World 07.5 synthetic operations report'
    rows = [('Region', 'Transactions', 'Subtotal cents')]
    rows += [(name, str(count), str(count * 275)) for name, count in [('North', 125), ('South', 150), ('West', 175)]]
    total_count = sum(int(item[1]) for item in rows[1:])
    total_cents = sum(int(item[2]) for item in rows[1:])
    rows.append(('Total', str(total_count), str(total_cents)))
    content = (paragraph(title, bold=True) + paragraph('Synthetic reconciliation of regional transactions.')
               + table(rows) + paragraph(f'Control total: {total_count} transactions; {total_cents} cents.'))
    entries = {
        '[Content_Types].xml': content_types({'word/document.xml': TYPES + 'wordprocessingml.document.main+xml'}),
        '_rels/.rels': relationships([('officeDocument', 'word/document.xml')]),
        'word/document.xml': (f'<w:document xmlns:w="{WORD}"><w:body>{content}'
                              '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
                              '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
                              'w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>'
                              '</w:body></w:document>'),
    }
    output = Path('world075-report.docx')
    write_package(output, entries)
    report('docx', clocks, prior, output.stat().st_size, output, syntheticRows=len(rows) - 2)


if __name__ == '__main__':
    main()
