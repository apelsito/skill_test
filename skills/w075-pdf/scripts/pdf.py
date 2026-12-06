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


import re
from zlib import compress, decompress

PATTERN = re.compile(rb'([0-9]+) 0 obj\n<< /Length ([0-9]+) /Filter /FlateDecode >>\nstream\n')
PAYLOAD = re.compile(rb'\(Synthetic page ([0-9]+) amount ([0-9]+)\) Tj')


def build_pdf(path, pages):
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               f'<< /Type /Pages /Count {len(pages)} /Kids [{" ".join(f"{4 + 2*i} 0 R" for i in range(len(pages)))}] >>'.encode(),
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for index, text in enumerate(pages):
        objects.append((f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources '
                        f'<< /Font << /F1 3 0 R >> >> /Contents {5 + index*2} 0 R >>').encode())
        stream = compress(f'BT /F1 16 Tf 72 720 Td ({text}) Tj ET\n'.encode('ascii'))
        objects.append(f'<< /Length {len(stream)} /Filter /FlateDecode >>\nstream\n'.encode() + stream + b'\nendstream')
    data = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(data))
        data.extend(f'{index} 0 obj\n'.encode() + body + b'\nendobj\n')
    start = len(data)
    data.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    data.extend(''.join(f'{offset:010} 00000 n \n' for offset in offsets).encode())
    data.extend(f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    path.write_bytes(data)


def extract(path):
    """Parse the generated fixture's known bounded PDF object and stream layout."""
    data = path.read_bytes()
    rows = []
    for obj in PATTERN.finditer(data):
        length = int(obj.group(2))
        start = obj.end()
        assert 0 < length < 1024 and data[start + length:].startswith(b'\nendstream')
        record = PAYLOAD.search(decompress(data[start:start + length]))
        assert record
        rows.append(tuple(int(value) for value in record.groups()))
    return rows


def main():
    prior = cpu_snapshot()
    clocks = (perf_counter_ns(), process_time_ns())
    input_file = Path('world075-pdf-source.pdf')
    expected = [(number, (209 * number) % 9999) for number in range(1, 65)]
    build_pdf(input_file, [f'Synthetic page {number} amount {amount}' for number, amount in expected])
    rows = extract(input_file)
    assert rows == expected
    selected = [(page, amount) for page, amount in rows if page % 8 == 0]
    summary = ['World 07.5 PDF extraction: 64 input pages',
               f'Selected {len(selected)} pages with control total {sum(amount for _, amount in selected)}']
    output = Path('world075-processed.pdf')
    build_pdf(output, [*summary, *[f'Selected page {page} amount {amount}' for page, amount in selected]])
    report('pdf', clocks, prior, input_file.stat().st_size + output.stat().st_size,
           output, syntheticPages=len(rows), selectedPages=len(selected))


if __name__ == '__main__':
    main()
