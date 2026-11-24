#!/usr/bin/env node
// Parse every $…$ / $$…$$ span of the given Markdown files with KaTeX.
// Exit 0 = all render, 1 = errors (printed), 3 = katex not installed.
// KaTeX is resolved from ./.tools/node_modules (run from the output folder) or the usual paths.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';

let katex;
for (const base of [path.resolve('.tools') + '/', process.cwd() + '/']) {
  try { katex = createRequire(base)('katex'); break; } catch {}
}
if (!katex) process.exit(3);

let bad = 0;
for (const file of process.argv.slice(2)) {
  const text = fs.readFileSync(file, 'utf8').replace(/```[\s\S]*?```/g, m => m.replace(/[^\n]/g, ' '))
    .replace(/`[^`\n]*`/g, m => ' '.repeat(m.length));
  const re = /\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g;
  for (const m of text.matchAll(re)) {
    const display = m[1] !== undefined;
    try { katex.renderToString(display ? m[1] : m[2], {displayMode: display, throwOnError: true, strict: 'ignore'}); }
    catch (e) {
      bad++;
      const line = text.slice(0, m.index).split('\n').length;
      console.log(`${file}:${line}: ${e.message.split('\n')[0]}`);
    }
  }
}
process.exit(bad ? 1 : 0);
