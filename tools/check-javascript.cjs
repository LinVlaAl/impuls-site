'use strict';

// Parse and compile only. Website scripts are never executed by this checker.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { spawnSync } = require('node:child_process');

function tagEnd(html, start) {
  let quote = '';
  for (let i = start; i < html.length; i++) {
    const c = html[i];
    if (quote) {
      if (c === quote) quote = '';
    } else if (c === '"' || c === "'") {
      quote = c;
    } else if (c === '>') {
      return i + 1;
    }
  }
  return html.length;
}

function attributes(text) {
  const result = Object.create(null);
  const pattern = /([^\s"'<>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g;
  let match;
  while ((match = pattern.exec(text))) {
    const key = match[1].toLowerCase();
    if (!Object.hasOwn(result, key)) {
      result[key] = match[2] ?? match[3] ?? match[4] ?? '';
    }
  }
  return result;
}

function collectScripts(html) {
  const scripts = [];
  let cursor = 0;
  while (cursor < html.length) {
    const start = html.indexOf('<', cursor);
    if (start < 0) break;
    if (html.startsWith('<!--', start)) {
      const end = html.indexOf('-->', start + 4);
      cursor = end < 0 ? html.length : end + 3;
      continue;
    }
    const opening = /^<([a-z][a-z0-9:-]*)(?=[\s/>])/i.exec(html.slice(start));
    if (!opening) {
      cursor = start + 1;
      continue;
    }
    const name = opening[1].toLowerCase();
    const end = tagEnd(html, start + opening[0].length);
    cursor = end;
    if (name === 'plaintext') break;
    if (!['script', 'style', 'textarea', 'title', 'xmp', 'iframe', 'noembed', 'noframes'].includes(name)) continue;
    const closing = new RegExp('</' + name + '(?=[\\s/>])[^>]*>', 'gi');
    closing.lastIndex = end;
    const close = closing.exec(html);
    const contentEnd = close ? close.index : html.length;
    if (name === 'script') {
      scripts.push({
        attrs: attributes(html.slice(start + opening[0].length, end - 1)),
        code: html.slice(end, contentEnd),
        line: html.slice(0, end).split('\n').length
      });
    }
    cursor = close ? closing.lastIndex : html.length;
  }
  return scripts;
}

function scriptKind(attrs) {
  if (Object.hasOwn(attrs, 'src')) return 'external';
  const type = (attrs.type || '').trim().toLowerCase();
  if (type === 'module') return 'module';
  const mime = type.split(';', 1)[0].trim();
  if (!mime || /^(?:application|text)\/(?:x-)?(?:java|ecma)script$/.test(mime) ||
      /^text\/javascript1\.[0-5]$/.test(mime) || ['text/jscript', 'text/livescript'].includes(mime)) {
    return 'classic';
  }
  return 'data';
}

function checkSource(code, filename, line = 1, kind = 'classic') {
  try {
    if (kind === 'module') {
      const result = spawnSync(process.execPath, ['--check', '--input-type=module'], {
        input: '\n'.repeat(line - 1) + code,
        encoding: 'utf8',
        maxBuffer: 8 * 1024 * 1024
      });
      if (result.error) throw result.error;
      if (result.status !== 0) {
        return filename + ': module syntax check failed\n' + (result.stderr || 'Node exited without diagnostics');
      }
    } else {
      new vm.Script(code, { filename, lineOffset: line - 1, displayErrors: true });
    }
    return null;
  } catch (error) {
    return error.stack || String(error);
  }
}

function main(files) {
  if (!files.length) {
    console.error('Usage: node tools/check-javascript.cjs file.html [file.js ...]');
    return 2;
  }
  let failed = false;
  for (const filename of files) {
    try {
      const source = fs.readFileSync(filename, 'utf8');
      const scripts = /\.html?$/i.test(filename)
        ? collectScripts(source)
        : [{ code: source, line: 1, attrs: { type: /\.mjs$/i.test(filename) ? 'module' : '' } }];
      const counts = { checked: 0, external: 0, data: 0 };
      for (let i = 0; i < scripts.length; i++) {
        const script = scripts[i];
        const kind = scriptKind(script.attrs);
        if (kind === 'external' || kind === 'data') {
          counts[kind]++;
          continue;
        }
        counts.checked++;
        const error = checkSource(script.code, filename, script.line, kind);
        if (error) {
          failed = true;
          console.error(filename + ': script #' + (i + 1) + ', line ' + script.line + '\n' + error);
        }
      }
      if (/\.html?$/i.test(filename) && !counts.checked) {
        failed = true;
        console.error(filename + ': no executable inline scripts found; inspect HTML manually.');
      }
      console.log(path.normalize(filename) + ': checked=' + counts.checked +
        ', external=' + counts.external + ', data=' + counts.data);
    } catch (error) {
      failed = true;
      console.error(filename + ': ' + error.message);
    }
  }
  return failed ? 1 : 0;
}

module.exports = { collectScripts, scriptKind, checkSource, main };
if (require.main === module) process.exitCode = main(process.argv.slice(2));
