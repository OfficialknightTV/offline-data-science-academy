const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../frontend/app.js'), 'utf8');
const start = source.indexOf('function markdown(text)');
const end = source.indexOf('\nfunction nav(', start);
const context = {esc: value => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')};
vm.createContext(context);
vm.runInContext(source.slice(start, end), context);
const render = context.markdown;
assert.equal(render('```sql\nSELECT 1 < 2;\n\n# literal comment\n```'), '<pre><code>SELECT 1 &lt; 2;\n\n# literal comment</code></pre>');
assert.equal(render('1. First\n2. Second'), '<ol>\n<li>First</li>\n<li>Second</li>\n</ol>');
assert.equal(render('## Title\n\n**Bold** and `a < b`'), '<h2>Title</h2>\n<p><strong>Bold</strong> and <code>a &lt; b</code></p>');
assert.equal(render('<script>alert(1)</script>'), '<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>');
assert.ok(render('![Chart](/assets/learning/accepted-april-activity.svg)').includes('src="/assets/learning/accepted-april-activity.svg"'));
assert.ok(!render('![Tracker](https://example.com/pixel.svg)').includes('<img'));
assert.ok(!render('[bad](javascript:alert(1))').includes('href="javascript:'));
assert.ok(render('[Kit](/api/external-labs/core-v1/bundle)').includes('href="/api/external-labs/core-v1/bundle"'));
assert.ok(!render('![x" onerror="bad](/assets/learning/model-evidence-flow.svg)').includes('alt="x" onerror='));
assert.equal(render('```powershell\n  Get-ChildItem\n```'), '<pre><code>  Get-ChildItem</code></pre>');
// Exercise every shipped lesson: code must survive rendering byte-for-byte
// after newline normalization and HTML escaping, including blank lines.
const root = path.join(__dirname, '../content');
const curriculum = JSON.parse(fs.readFileSync(path.join(root, 'curriculum/curriculum.json'), 'utf8'));
let blocks = 0;
for (const lesson of curriculum.lessons) {
  const body = fs.readFileSync(path.join(root, lesson.body_path), 'utf8').replace(/\r\n?/g, '\n');
  const html = render(body);
  for (const match of body.matchAll(/^[ \t]*```[^`\n]*\n([\s\S]*?)\n[ \t]*```[ \t]*$/gm)) {
    assert.ok(html.includes(`<pre><code>${context.esc(match[1])}</code></pre>`), `${lesson.id}: code changed during rendering`);
    blocks++;
  }
}
assert.ok(blocks > 0, 'The corpus check must inspect real code blocks');
console.log(`Lesson renderer checks passed: ${curriculum.lessons.length} lessons, ${blocks} code blocks.`);
