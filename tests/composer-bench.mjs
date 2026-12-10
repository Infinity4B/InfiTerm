// node tests/composer-bench.mjs — same fixtures, cursor positions and outputs.
import assert from 'node:assert/strict';
import { performance } from 'node:perf_hooks';
import { cpLength, cpToIndex } from '../web/composer-text.js';
const before = [(s) => [...s].length, (s, i) => [...s].slice(0, i).join('').length];
const after = [cpLength, cpToIndex];
for (const [name, line, n] of [['command', 'git status', 50000], ['ASCII-64KiB', 'paste shell cmd '.repeat(4400), 128],
    ['CJK-16Ki', '终端内容'.repeat(4096), 128], ['emoji-4Ki', '🚀a键'.repeat(1024), 128]]) {
  const run = ([len, idx]) => {
    let check = 0;
    const start = performance.now();
    for (let i = 0; i < n; i++) check += len(line) + idx(line, ((i + 1) * 7919) % line.length);
    return [(performance.now() - start) / n, check];
  };
  const med = a => a.sort((a,b) => a-b)[2];
  const samples = [[], []];
  for (let trial = -1; trial < 5; trial++) {
    const results = trial % 2 === 0 ? [run(before),run(after)] : [run(after),run(before)].reverse();
    assert.equal(results[0][1], results[1][1]);
    if (trial >= 0) results.forEach(([v], k) => samples[k].push(v));
  }
  const [oldMs, newMs] = samples.map(med);
  console.log(JSON.stringify({name, chars: line.length, oldMs, newMs, speedup: oldMs / newMs}));
}
