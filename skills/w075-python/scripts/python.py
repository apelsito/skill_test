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


from tempfile import TemporaryDirectory


def main():
    prior = cpu_snapshot()
    clocks = (perf_counter_ns(), process_time_ns())
    blocks = [bytes([(position * 13 + index) % 256 for position in range(64 * 1024)])
              for index in range(320)]
    input_hash = sha256()
    written = 0
    with TemporaryDirectory(prefix='world075-py-', dir='.') as scratch:
        target = Path(scratch) / 'blocks.bin'
        with target.open('wb') as stream:
            for block in blocks:
                written += stream.write(block)
                input_hash.update(block)
        disk_hash = sha256()
        read = 0
        with target.open('rb') as stream:
            for data in iter(lambda: stream.read(256 * 1024), b''):
                read += len(data)
                disk_hash.update(data)
        assert read == written and input_hash.digest() == disk_hash.digest()
    hash_rounds = 48
    repeated = sha256()
    for _ in range(hash_rounds):
        for block in blocks:
            repeated.update(block)
    values = {'payloadBytes': written, 'filesystemBytesWritten': written, 'filesystemBytesRead': read,
              'rounds': hash_rounds, 'hashInputBytes': hash_rounds * written,
              'hashSHA256': repeated.hexdigest(), 'fileSHA256': input_hash.hexdigest()}
    output = Path('world075-python.json')
    output.write_text(json.dumps(values, sort_keys=True, separators=(',', ':')) + '\n')
    report('python', clocks, prior, max(written, output.stat().st_size), output)


if __name__ == '__main__':
    main()
