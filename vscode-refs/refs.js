// How a ref such as `je-streams@3.4` names a file in this repository. No VS Code code here, so
// check.js can run it with plain node. The folders are the registries of environments/local.yaml, the
// LLM judges, the evaluator sets, the run manifests, the experiments, the judging manifests, the
// analysis manifests and the cases. A deterministic evaluator, such as `golden@1`, has no file of its
// own: its ref names the line of evaluation/evals/evaluators.py, evaluation/evals/rules.py or evaluation/evals/measures.py that
// defines it. A run id, such as `20251125T220254Z-480891`, names its run record.
const fs = require('fs');
const path = require('path');

// A lowercase name, `@`, and a version of numbers joined by dots. The name can't follow a letter,
// digit, dot, hyphen, slash or `@`, so `je-streams@3.4` doesn't also give `streams@3.4`; and the
// version can't run on into more letters or digits.
const REF = /(?<![\w.\-/@])([a-z0-9][a-z0-9.-]*)@(\d+(?:\.\d+)*)(?![\w@.]*\w)/g;

// A run id, by the runner's rule (RunId in execution/runner/src/runner/domain.py): the UTC time and six hex
// digits. It names the run record, runs/.../run.yaml, whose `run:` line holds it. The first records,
// made by hand, have names for ids, such as 2025-11-24-understanding-sonnet-subagent-1: those don't
// link.
const RUN_ID = /(?<![\w-])\d{8}T\d{6}Z-[0-9a-f]{6}(?![\w-])/g;
const RUN_ID_ONLY = /^\d{8}T\d{6}Z-[0-9a-f]{6}$/;

// `environment: local` names environments/local.yaml.
const ENVIRONMENT = /^(\s*environment:\s*)([a-z0-9-]+)/;

// This machine's environment, environments/local.yaml, as an object: each `key: value` line, and
// each heading (`registries:`) as an object of the lines indented under it. The file holds nothing
// else but comments, so it is read with no YAML library, and check.js runs with plain node.
function environment(root) {
  const found = {};
  let heading = null;
  for (const line of fs.readFileSync(path.join(root, 'environments/local.yaml'), 'utf8').split('\n')) {
    const m = line.replace(/(^|\s)#.*$/, '').match(/^(\s*)([a-z_]+):\s*(.*?)\s*$/);
    if (!m) continue;
    const [, indent, key, value] = m;
    if (indent && heading) found[heading][key] = value;
    else if (!indent) [heading, found[key]] = value ? [null, value] : [key, {}];
  }
  return found;
}

// Where the file of `<name>@<version>` can be, as the environment says: <folder>/<name>/<version><ending>
// for each registry, each kind of manifest and the cases, in the file's order. The first file that
// exists is the one. A name can be used in more than one place (`streams` is a prompt and a
// deterministic evaluator). An LLM judge's prompt has a two-part version (`one-matter@1.0`), so it
// never reads as its evaluator. Read once for each root: reload the window after the file changes.
const ENDINGS = { prompts: '.md' };
const placesOf = new Map();
function places(root) {
  if (!placesOf.has(root)) {
    const env = environment(root);
    placesOf.set(root, [
      ...Object.entries(env.registries).map(([kind, folder]) => [folder, ENDINGS[kind] || '.yaml']),
      ...Object.values(env.manifests).map((folder) => [folder, '.yaml']),
      [env.cases, '/bundle.json'],
    ]);
  }
  return placesOf.get(root);
}

// Where the records are, as the environment says.
function runsOf(root) {
  return environment(root).runs;
}

// Where a deterministic evaluator is defined: the first line of one of these files that holds its ref in
// double quotes, as in `EvaluatorRef.parse("golden@1")` or `evaluator("numbers@1", ...)`. They are
// tried after the places, so a quoted ref that has a file, such as an output schema, stays that
// file's.
const DEFINED_IN = ['evaluation/evals/evaluators.py', 'evaluation/evals/rules.py', 'evaluation/evals/measures.py'];

const QUOTED_REF = /"([a-z0-9][a-z0-9.-]*@\d+(?:\.\d+)*)"/g;

// A deterministic evaluator's definition itself: its ref in `EvaluatorRef.parse(...)` or `evaluator(...)`.
const DEFINITION = /(?:EvaluatorRef\.parse|evaluator)\("([a-z0-9][a-z0-9.-]*@\d+(?:\.\d+)*)"/g;

const VERSION = /^\d+(?:\.\d+)*$/;

// Folders the index doesn't read: tools, caches, Git, books and downloaded datasets.
const SKIPPED = new Set(['.git', '.venv', 'node_modules', '__pycache__', '.pytest_cache', 'var', 'external']);

// Kinds of file that can name a ref.
const READ = new Set(['.yaml', '.yml', '.md', '.py', '.j2']);

// Where `<name>@<version>` is: { file, line }, file relative to the root and line counted from 0
// (0 for a file of its own), or null.
function resolve(root, name, version) {
  for (const [folder, ending] of places(root)) {
    const file = `${folder}/${name}/${version}${ending}`;
    if (fs.existsSync(path.join(root, file))) return { file, line: 0 };
  }
  for (const file of DEFINED_IN) {
    const line = quotedRefs(root, file).get(`${name}@${version}`);
    if (line !== undefined) return { file, line };
  }
  return null;
}

// Every file `<name>@<version>` names: each place where a file exists, and the deterministic evaluator
// it defines, if any. More than one is a mistake: `node vscode-refs/check.js` lists them.
function everywhere(root, name, version) {
  const found = [];
  for (const [folder, ending] of places(root)) {
    const file = `${folder}/${name}/${version}${ending}`;
    if (fs.existsSync(path.join(root, file))) found.push(file);
  }
  for (const file of DEFINED_IN) {
    const full = path.join(root, file);
    if (!fs.existsSync(full)) continue;
    const text = fs.readFileSync(full, 'utf8');
    for (const m of text.matchAll(DEFINITION)) if (m[1] === `${name}@${version}`) found.push(file);
  }
  return found;
}

// Where a ref or a run id is: { file, line }, or null.
function locate(root, key) {
  if (RUN_ID_ONLY.test(key)) {
    const file = runRecords(root).get(key);
    return file ? { file, line: 0 } : null;
  }
  const [name, version] = key.split('@');
  return resolve(root, name, version);
}

// The id in a run record's `run:` line, or null for any other file.
function runIdOf(root, rel) {
  const parts = rel.split(path.sep).join('/');
  if (!parts.startsWith(runsOf(root) + '/') || !parts.endsWith('/run.yaml')) return null;
  const id = fs.readFileSync(path.join(root, rel), 'utf8').match(/^run: (\S+)/m);
  return id && RUN_ID_ONLY.test(id[1]) ? id[1] : null;
}

// Each run record by its id: a Map from id to the record's file, relative to the root.
function runRecords(root) {
  const records = new Map();
  const runs = runsOf(root);
  if (!fs.existsSync(path.join(root, runs))) return records;
  for (const file of files(root, runs)) {
    const id = runIdOf(root, file);
    if (id) records.set(id, file);
  }
  return records;
}

// Each ref a file holds in double quotes: a Map from ref to the first line that holds it.
function quotedRefs(root, file) {
  const quoted = new Map();
  const full = path.join(root, file);
  if (!fs.existsSync(full)) return quoted;
  fs.readFileSync(full, 'utf8')
    .split('\n')
    .forEach((text, line) => {
      for (const m of text.matchAll(QUOTED_REF)) if (!quoted.has(m[1])) quoted.set(m[1], line);
    });
  return quoted;
}

// The deterministic evaluators a file defines, as [{ ref, line, start }], start being the first line of the
// statement that holds the ref: none for a file outside DEFINED_IN.
function definitionsIn(root, file) {
  if (!DEFINED_IN.includes(file)) return [];
  const lines = fs.readFileSync(path.join(root, file), 'utf8').split('\n');
  return [...quotedRefs(root, file)]
    .filter(([ref, line]) => {
      const [name, version] = ref.split('@');
      const at = resolve(root, name, version);
      return at.file === file && at.line === line;
    })
    .map(([ref, line]) => ({ ref, line, start: statementStart(lines, line) }));
}

// The first line of the statement that holds line `at`: after the blank or comment line above it.
function statementStart(lines, at) {
  let start = at;
  while (start > 0 && lines[start - 1].trim() && !lines[start - 1].startsWith('#')) start -= 1;
  return start;
}

// Each ref, run id and environment in one line of text that names a file or a line:
// { ref, start, end, file, line }, where ref is null for an environment.
function linksInLine(root, text) {
  const links = [];
  for (const m of text.matchAll(REF)) {
    const at = resolve(root, m[1], m[2]);
    if (at) links.push({ ref: m[0], start: m.index, end: m.index + m[0].length, ...at });
  }
  const ids = [...text.matchAll(RUN_ID)];
  const records = ids.length ? runRecords(root) : new Map();
  for (const m of ids) {
    const file = records.get(m[0]);
    if (file) links.push({ ref: m[0], start: m.index, end: m.index + m[0].length, file, line: 0 });
  }
  const env = text.match(ENVIRONMENT);
  if (env) {
    const file = `environments/${env[2]}.yaml`;
    const start = env[1].length;
    const end = start + env[2].length;
    if (fs.existsSync(path.join(root, file))) links.push({ ref: null, start, end, file, line: 0 });
  }
  return links;
}

// The ref of a versioned file, from its path relative to the root, or null. Every file in a case's
// folder (bundle.json, events.yaml, golden/) is that case.
function refOfFile(root, rel) {
  const parts = rel.split(path.sep).join('/');
  for (const [folder, ending] of places(root)) {
    if (!parts.startsWith(folder + '/')) continue;
    const [name, rest, ...more] = parts.slice(folder.length + 1).split('/');
    if (!name || !rest) return null;
    if (ending.startsWith('/')) return more.length && VERSION.test(rest) ? `${name}@${rest}` : null;
    if (more.length || !rest.endsWith(ending)) return null;
    const version = rest.slice(0, -ending.length);
    return VERSION.test(version) ? `${name}@${version}` : null;
  }
  return null;
}

// Every file the index reads, relative to the root.
function files(root, dir = '') {
  const found = [];
  for (const entry of fs.readdirSync(path.join(root, dir), { withFileTypes: true })) {
    const rel = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (!SKIPPED.has(entry.name)) found.push(...files(root, rel));
    } else if (READ.has(path.extname(entry.name))) {
      found.push(rel);
    }
  }
  return found;
}

// Each ref and run id named anywhere, whether or not it names a file: a Map from it to
// [{ file, line, start, end }], file relative to the root and line counted from 0.
function index(root) {
  const usages = new Map();
  for (const file of files(root)) {
    const lines = fs.readFileSync(path.join(root, file), 'utf8').split('\n');
    lines.forEach((text, line) => {
      for (const m of [...text.matchAll(REF), ...text.matchAll(RUN_ID)]) {
        if (!usages.has(m[0])) usages.set(m[0], []);
        usages.get(m[0]).push({ file, line, start: m.index, end: m.index + m[0].length });
      }
    });
  }
  return usages;
}

// The most a hover shows: every file of artifacts/registry/ is shorter, and a case's bundle.json is cut.
const SHOWN_LINES = 200;
const SHOWN_CHARS = 20000;

// What a hover shows of the place at line `at` of `rel`: { lines, total }, where total is how
// many lines there are to show. For a deterministic evaluator, that's the statement that defines it, from
// the blank or comment line above it to the blank line below; for any other file, the whole file.
// At most SHOWN_LINES lines and SHOWN_CHARS characters are shown, and always one line.
function preview(root, rel, at = 0) {
  let lines = fs.readFileSync(path.join(root, rel), 'utf8').trimEnd().split('\n');
  if (DEFINED_IN.includes(rel)) {
    const end = lines.findIndex((line, n) => n > at && !line.trim());
    lines = lines.slice(statementStart(lines, at), end === -1 ? undefined : end);
  }
  const shown = [];
  let chars = 0;
  for (const line of lines) {
    if (shown.length === SHOWN_LINES || (shown.length && chars + line.length > SHOWN_CHARS)) break;
    shown.push(line);
    chars += line.length + 1;
  }
  return { lines: shown, total: lines.length };
}

module.exports = {
  REF,
  environment,
  resolve,
  everywhere,
  locate,
  runIdOf,
  definitionsIn,
  linksInLine,
  refOfFile,
  files,
  index,
  preview,
};
