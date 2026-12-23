'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { collectScripts, scriptKind, checkSource } = require('../tools/check-javascript.cjs');

test('collects inline scripts in order and preserves their source lines', () => {
  const scripts = collectScripts('<!doctype html>\n<script>\nconst a = 1;\n</script>\n<SCRIPT>const b = 2;</SCRIPT>');
  assert.equal(scripts.length, 2);
  assert.equal(scripts[0].line, 2);
  assert.equal(scripts[1].line, 5);
  assert.equal(scripts[0].code, '\nconst a = 1;\n');
});

test('ignores comments and script-looking content in raw-text elements', () => {
  const html = '<!-- <script>bad(</script> -->' +
    '<textarea><script>bad(</script></textarea>' +
    '<style>/* <script>bad(</script> */</style>' +
    '<title><script>bad(</script></title>' +
    '<script>const ok = 1;</script>';
  assert.equal(collectScripts(html).length, 1);
});

test('does not terminate a quoted attribute at a greater-than sign', () => {
  const scripts = collectScripts('<script data-label="a>b" type="text/javascript">const a = 1;</script>');
  assert.equal(scripts[0].code, 'const a = 1;');
  assert.equal(scripts[0].attrs['data-label'], 'a>b');
});

test('classifies scripts without compiling JSON or external sources', () => {
  const scripts = collectScripts('<script type="application/ld+json">{"a":1}</script>' +
    '<script SRC="app.js"></script><script type="module">export {};</script>' +
    '<script type="text/javascript; charset=utf-8">let a;</script>');
  assert.deepEqual(scripts.map(s => scriptKind(s.attrs)), ['data', 'external', 'module', 'classic']);
});

test('compiles scripts without executing website code', () => {
  assert.equal(checkSource('throw new Error("must not run");', 'fixture.html'), null);
  assert.equal(checkSource('process.exit(99);', 'fixture.html'), null);
  assert.match(checkSource('const broken = ;', 'fixture.html', 12), /fixture\.html:12/);
});

test('validates modules without resolving imports or executing code', () => {
  assert.equal(checkSource('import x from "./missing.js"; export { x };', 'fixture.html', 1, 'module'), null);
  assert.notEqual(checkSource('export const broken = ;', 'fixture.html', 1, 'module'), null);
});

test('handles duplicate attributes using the first value', () => {
  const scripts = collectScripts('<script type="application/json" type="module">{}</script>');
  assert.equal(scriptKind(scripts[0].attrs), 'data');
});

test('keeps script content containing less-than expressions', () => {
  const scripts = collectScripts('<script>if (1 < 2) { const x = "<div>"; }</script>');
  assert.equal(scripts.length, 1);
  assert.equal(checkSource(scripts[0].code, 'fixture.html'), null);
});
