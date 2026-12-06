'use strict';

const assert = require('node:assert/strict');
const { writeFileSync } = require('node:fs');
const { basename } = require('node:path');
const isNumber = require('is-number');
const { version } = require('is-number/package.json');

const [option, output, ...rest] = process.argv.slice(2);
assert(option === '--output' && output && basename(output) === 'node-result.json' && rest.length === 0,
  'Expected --output with a node-result.json destination');

const numeric = isNumber('1234');
const nonNumeric = isNumber('synthetic');
assert.equal(version, '7.0.0');
assert.equal(numeric, true);
assert.equal(nonNumeric, false);

const result = { package: 'is-number', version, numeric, nonNumeric };
writeFileSync(output, JSON.stringify(result) + '\n', { encoding: 'utf8', flag: 'wx' });
