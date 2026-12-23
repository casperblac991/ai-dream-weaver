#!/usr/bin/env node
// Guard: homepage displayed symbol count must match WeaverDream.SYMBOLS.length.
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.join(__dirname, '..');
const engine = fs.readFileSync(path.join(root, 'js/dream-engine.js'), 'utf8');
const index = fs.readFileSync(path.join(root, 'index.html'), 'utf8');

const sandbox = { window: {}, console };
vm.createContext(sandbox);
vm.runInContext(engine, sandbox, { filename: 'js/dream-engine.js' });

const symbols = sandbox.window.WeaverDream && sandbox.window.WeaverDream.SYMBOLS;
if (!Array.isArray(symbols) || symbols.length === 0) {
  console.error('FAIL: WeaverDream.SYMBOLS missing or empty');
  process.exit(1);
}

const fallback = index.match(/id="symbol-count"[^>]*>\s*(\d+)\s*</);
if (!fallback) {
  console.error('FAIL: #symbol-count fallback not found in index.html');
  process.exit(1);
}
if (!/symbol-count'\)\.textContent\s*=\s*WeaverDream\.SYMBOLS\.length/.test(index)) {
  console.error('FAIL: index.html does not set #symbol-count from WeaverDream.SYMBOLS.length');
  process.exit(1);
}

const displayed = Number(fallback[1]);
if (displayed !== symbols.length) {
  console.error(`FAIL: displayed symbol count ${displayed} != SYMBOLS.length ${symbols.length}`);
  process.exit(1);
}
console.log(`OK: symbol count ${displayed} == SYMBOLS.length ${symbols.length}`);
