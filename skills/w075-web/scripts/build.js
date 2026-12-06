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

// Build one self-contained frontend from synthetic data, styles and a client module.
const series = [
    { region: 'North', completed: 125, rejected: 3 },
    { region: 'South', completed: 150, rejected: 4 },
    { region: 'West', completed: 175, rejected: 5 }
];
const totals = series.reduce((sum, row) => sum + row.completed, 0);
const rows = series.map((row) => '<tr><th scope="row">' + row.region + '</th><td>'+row.completed+'</td><td>'+row.rejected+'</td></tr>');
const css = 'body{font:1rem system-ui,sans-serif;color:#173045;margin:3rem auto;width:min(42rem,90vw)} table{border-collapse:collapse;width:100%} th,td{text-align:left;padding:.55rem;border-bottom:1px solid #b9c9d2} button{padding:.5rem}';
const client = '(function(){const button=document.querySelector("button");button.addEventListener("click",function(){const row=document.querySelector("tfoot");row.hidden=!row.hidden;button.setAttribute("aria-expanded",String(!row.hidden));});})();';
const html = [
    '<!doctype html><html lang="en"><head><meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width,initial-scale=1">',
    '<title>Synthetic operations report</title><style>' + css + '</style></head>',
    '<body><main><h1>Synthetic operations report</h1><button aria-controls="total" aria-expanded="true">Toggle totals</button>',
    '<table><caption>Regional reconciliation</caption><thead><tr><th>Region</th><th>Completed</th><th>Rejected</th></tr></thead>',
    '<tbody>' + rows.join('') + '</tbody><tfoot id="total"><tr><th>Completed total</th><td>'+totals+'</td><td>12</td></tr></tfoot>',
    '</table></main><script>' + client + '</script></body></html>'
].join('') + '\n';
const filename = 'world075-report.html';
const data = Buffer.from(html, 'utf8');
fs.writeFileSync(filename, data, { flag: 'wx' });

const cpu = process.cpuUsage(cpuStarted);
const metrics = {
    workload: 'web',
    scriptWallSeconds: Number(process.hrtime.bigint() - wallStarted) / 1e9,
    scriptCpuSeconds: (cpu.user + cpu.system) / 1e6,
    processPeakRSSBytes: process.resourceUsage().maxRSS * 1024,
    workspaceBytes: data.length,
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
