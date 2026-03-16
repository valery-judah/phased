// Checks refs.js against this repository: how many refs and run ids it finds, which name no file,
// and which name two: a ref names one file, so a second is a mistake, such as a prompt `streams@1`
// beside the deterministic evaluator `streams@1`.
// Run from the repository root: node vscode-refs/check.js
const path = require('path');
const refs = require('./refs');

const root = path.resolve(__dirname, '..');
const usages = refs.index(root);

// Refs to things that aren't files: the engine, the runner, the evals code and Python.
const NOT_FILES = /^(phased|runner|evals|python)@/;

let named = 0;
let runs = 0;
let distinct = 0;
const missing = [];
const twice = [];
for (const [ref, places] of usages) {
  if (NOT_FILES.test(ref)) continue;
  if (!refs.locate(root, ref)) missing.push([ref, places]);
  else if (ref.includes('@')) (named += places.length), (distinct += 1);
  else runs += places.length;
  if (ref.includes('@')) {
    const found = refs.everywhere(root, ...ref.split('@'));
    if (found.length > 1) twice.push([ref, found]);
  }
}

console.log(`files read: ${refs.files(root).length}`);
console.log(`refs that name a file: ${named}, of ${distinct} distinct refs`);
console.log(`run ids that name a run record: ${runs}`);
console.log(`refs that name two files: ${twice.length}`);
for (const [ref, found] of twice.sort()) console.log(`  ${ref}  (${found.join(', ')})`);
console.log(`refs and run ids that name no file: ${missing.length}`);
for (const [ref, places] of missing.sort()) {
  console.log(`  ${ref}  (${places.length}x, first in ${places[0].file}:${places[0].line + 1})`);
}
