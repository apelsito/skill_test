'use strict';

const assert = require('assert');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

function readCgroup(file) {
    try {
        const self = fs.readFileSync('/proc/self/cgroup', 'utf8');
        const entry = self.split('\n').find((line) => line.startsWith('0::'));
        const root = '/sys/fs/cgroup';
        const leaf = entry === undefined ? root : path.join(root, entry.slice(3));
        const base = fs.existsSync(path.join(leaf, 'cpu.stat')) ? leaf : root;
        return fs.readFileSync(path.join(base, file), 'utf8').trim();
    } catch {
        return '';
    }
}

function readCounters(file) {
    return Object.fromEntries(readCgroup(file).split('\n').filter(Boolean).map((line) => {
        const [key, value] = line.split(/\s+/);
        return [key, Number(value)];
    }));
}

const guestStarted = readCounters('cpu.stat');

const wallStarted = process.hrtime.bigint();
const cpuStarted = process.cpuUsage();
const blocks = Array.from({ length: 12 }, (_, i) => Buffer.alloc(1024 * 1024, i));
const directory = fs.mkdtempSync(path.join(process.cwd(), 'world075-node-'));
const testFile = path.join(directory, 'blocks.bin');
const inputHash = crypto.createHash('sha256');
const diskHash = crypto.createHash('sha256');
let written = 0;
let read = 0;
try {
    const writer = fs.openSync(testFile, 'wx');
    try {
        for (const block of blocks) {
            written += fs.writeSync(writer, block);
            inputHash.update(block);
        }
        fs.fsyncSync(writer);
    } finally {
        fs.closeSync(writer);
    }
    const reader = fs.openSync(testFile, 'r');
    try {
        const block = Buffer.alloc(256 * 1024);
        let count;
        while ((count = fs.readSync(reader, block)) > 0) {
            read += count;
            diskHash.update(block.subarray(0, count));
        }
    } finally {
        fs.closeSync(reader);
    }
    assert.equal(read, written);
    assert.equal(diskHash.digest('hex'), inputHash.digest('hex'));
} finally {
    if (fs.existsSync(testFile)) fs.unlinkSync(testFile);
    fs.rmdirSync(directory);
}

const encoder = crypto.createHash('sha256');
for (let round = 0; round < 96; round++) {
    for (const block of blocks) encoder.update(block);
}
const report = {
    fixture: 'synthetic deterministic blocks',
    memoryPayloadBytes: blocks.reduce((length, block) => length + block.length, 0),
    filesystemBytesWritten: written,
    filesystemBytesRead: read,
    hashInputBytes: 96 * written,
    hashSHA256: encoder.digest('hex')
};
const filename = 'world075-node.json';
const data = Buffer.from(JSON.stringify(report) + '\n');
fs.writeFileSync(filename, data, { flag: 'wx' });
const cpu = process.cpuUsage(cpuStarted);
const metrics = {
    workload: 'node',
    scriptWallSeconds: Number(process.hrtime.bigint() - wallStarted) / 1e9,
    scriptCpuSeconds: (cpu.user + cpu.system) / 1e6,
    processPeakRSSBytes: process.resourceUsage().maxRSS * 1024,
    workspaceBytes: Math.max(written, data.length),
    artifactBytes: data.length,
    artifactSHA256: crypto.createHash('sha256').update(data).digest('hex')
};
const guestFinished = readCounters('cpu.stat');
for (const [field, key] of [['guestCpuUsageUsec', 'usage_usec'], ['guestThrottledUsec', 'throttled_usec'],
        ['guestThrottledPeriods', 'nr_throttled']]) {
    if (Number.isFinite(guestStarted[key]) && Number.isFinite(guestFinished[key])) {
        metrics[field] = guestFinished[key] - guestStarted[key];
    }
}
for (const [field, file] of [['guestMemoryPeakBytes', 'memory.peak'], ['guestMemoryLimitBytes', 'memory.max']]) {
    const value = readCgroup(file);
    if (/^\d+$/.test(value)) metrics[field] = Number(value);
}
const events = readCounters('memory.events');
for (const key of ['max', 'oom', 'oom_kill']) {
    if (Number.isFinite(events[key])) metrics['guestMemoryEvent_' + key] = events[key];
}
console.log('WORLD075_METRICS ' + JSON.stringify(metrics));
