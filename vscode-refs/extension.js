// The VS Code side of refs.js, in any file of this repository:
// - Cmd-click, F12 or Peek Definition on a ref such as `je-streams@3.4` opens its file, and on a
//   deterministic evaluator such as `golden@1` the line that defines it;
// - hovering over a ref shows its file, or the evaluator's code;
// - Find All References (Shift-F12) on a ref, or anywhere in a versioned file, lists the files
//   that name it, and a line above each versioned file and each evaluator's definition counts them;
// - a run id opens its run record, and Shift-F12 in a run record lists the judgings that judged it.
const fs = require('fs');
const path = require('path');
const vscode = require('vscode');
const refs = require('./refs');

function activate(context) {
  const folder = (vscode.workspace.workspaceFolders || []).find((f) =>
    fs.existsSync(path.join(f.uri.fsPath, 'execution', 'deploy', 'local.yaml')),
  );
  if (!folder) return;
  const root = folder.uri.fsPath;
  const fileUri = (rel) => vscode.Uri.file(path.join(root, rel));
  const inRepo = (doc) => doc.uri.scheme === 'file' && doc.uri.fsPath.startsWith(root + path.sep);

  // Where each ref is named, read from disk when first needed and again after any file changes.
  let usages = null;
  const lensesChanged = new vscode.EventEmitter();
  const forget = () => {
    usages = null;
    lensesChanged.fire();
  };
  const pattern = new vscode.RelativePattern(folder, '**/*.{yaml,yml,md,py,j2}');
  const watcher = vscode.workspace.createFileSystemWatcher(pattern);
  watcher.onDidCreate(forget);
  watcher.onDidChange(forget);
  watcher.onDidDelete(forget);

  // The ref, run id or environment under the cursor that names a file, or undefined.
  const linkAt = (doc, pos) =>
    refs.linksInLine(root, doc.lineAt(pos.line).text).find((l) => l.start <= pos.character && pos.character <= l.end);

  // The places, outside the file itself, that name `ref`.
  const placesNaming = (ref, self) => {
    usages = usages || refs.index(root);
    return (usages.get(ref) || [])
      .filter((u) => path.join(root, u.file) !== self)
      .map((u) => new vscode.Location(fileUri(u.file), new vscode.Range(u.line, u.start, u.line, u.end)));
  };

  // The ref of a versioned file, or the id of a run record.
  const ownRef = (doc) => {
    const rel = path.relative(root, doc.uri.fsPath);
    return refs.refOfFile(root, rel) || refs.runIdOf(root, rel);
  };

  const selector = { scheme: 'file' };
  context.subscriptions.push(
    watcher,
    vscode.languages.registerDefinitionProvider(selector, {
      provideDefinition(doc, pos) {
        const link = inRepo(doc) && linkAt(doc, pos);
        if (!link) return undefined;
        const start = new vscode.Range(link.line, 0, link.line, 0);
        return [
          {
            originSelectionRange: new vscode.Range(pos.line, link.start, pos.line, link.end),
            targetUri: fileUri(link.file),
            targetRange: start,
            targetSelectionRange: start,
          },
        ];
      },
    }),
    vscode.languages.registerHoverProvider(selector, {
      provideHover(doc, pos) {
        const link = inRepo(doc) && linkAt(doc, pos);
        if (!link) return undefined;
        const text = new vscode.MarkdownString();
        const where = link.line ? `${link.file}:${link.line + 1}` : link.file;
        text.appendMarkdown(`[${where}](${fileUri(link.file)}#L${link.line + 1})\n\n`);
        const { lines, total } = refs.preview(root, link.file, link.line);
        text.appendCodeblock(lines.join('\n'), LANGUAGES[path.extname(link.file)] || 'text');
        if (lines.length < total) text.appendMarkdown(`\n\nThe first ${lines.length} of ${total} lines.`);
        return new vscode.Hover(text, new vscode.Range(pos.line, link.start, pos.line, link.end));
      },
    }),
    vscode.languages.registerReferenceProvider(selector, {
      provideReferences(doc, pos, ctx) {
        if (!inRepo(doc)) return undefined;
        const link = linkAt(doc, pos);
        const ref = link && link.ref ? link.ref : ownRef(doc);
        if (!ref) return undefined;
        const places = placesNaming(ref, doc.uri.fsPath);
        const at = refs.locate(root, ref);
        if (ctx.includeDeclaration && at) {
          places.unshift(new vscode.Location(fileUri(at.file), new vscode.Position(at.line, 0)));
        }
        return places;
      },
    }),
    vscode.languages.registerCodeLensProvider(selector, {
      onDidChangeCodeLenses: lensesChanged.event,
      provideCodeLenses(doc) {
        if (!inRepo(doc)) return [];
        const ref = ownRef(doc);
        if (ref) {
          const idLine = doc.getText().split('\n').findIndex((line) => line.startsWith('id:'));
          return [countLens(doc, ref, Math.max(idLine, 0))];
        }
        const rel = path.relative(root, doc.uri.fsPath).split(path.sep).join('/');
        return refs.definitionsIn(root, rel).map((d) => countLens(doc, d.ref, d.start));
      },
    }),
  );

  // A line above `line` of `doc` that counts the places naming `ref`; a click lists them.
  function countLens(doc, ref, line) {
    const places = placesNaming(ref, doc.uri.fsPath);
    const files = new Set(places.map((p) => p.uri.fsPath)).size;
    const title = places.length
      ? `${ref}: named ${places.length} ${places.length === 1 ? 'time' : 'times'} in ${files} ` +
        `${files === 1 ? 'file' : 'files'}`
      : `${ref}: named in no other file`;
    const at = new vscode.Position(line, 0);
    const command = places.length
      ? { title, command: 'editor.action.showReferences', arguments: [doc.uri, at, places] }
      : { title, command: '' };
    return new vscode.CodeLens(new vscode.Range(line, 0, line, 0), command);
  }
}

// The code block language of a hover, by file ending.
const LANGUAGES = { '.yaml': 'yaml', '.json': 'json', '.md': 'markdown', '.py': 'python', '.j2': 'jinja' };

module.exports = { activate };
