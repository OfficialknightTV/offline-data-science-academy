const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '../mobile/ios/App/academy-ios.js'), 'utf8');
const textBody = text => Buffer.from(text, 'utf8').toString('base64');
const response = (text = '{}', status = 200, headers = {'Content-Type': 'application/json'}) =>
  ({status, headers, bodyBase64: textBody(text)});

function browser(options = {}) {
  const messages = [], external = [], errors = [], listeners = {};
  function element(tagName) {
    return {tagName, children: [], attributes: {}, style: {}, textContent: '',
      setAttribute(name, value) { this.attributes[name] = value; },
      append(...nodes) { for (const node of nodes) { node.parentElement = this; this.children.push(node); } },
      remove() { if (this.parentElement) this.parentElement.children = this.parentElement.children.filter(node => node !== this); }};
  }
  const body = element('body');
  function find(node, id) {
    if (node.id === id) return node;
    for (const child of node.children) { const result = find(child, id); if (result) return result; }
    return null;
  }
  const original = async (input, init) => {
    external.push([input, init]);
    if (String(input).startsWith('blob:')) return fetch(input, init);
    return new Response('external response', {status: 200});
  };
  const context = {
    Request, Headers, Response, Blob, URL, Uint8Array, DOMException, AbortController,
    btoa, atob, console: {error: (...args) => errors.push(args)},
    location: {href: options.href || 'academy://localhost/index.html'},
    fetch: original, navigator: options.navigator || {},
    document: {body, createElement: element, getElementById(id) { return find(body, id); },
      addEventListener(type, callback) { listeners[type] = callback; }},
    webkit: options.noBridge ? undefined : {messageHandlers: {academy: {postMessage(message) {
      messages.push(message);
      return options.reply ? options.reply(message) : Promise.resolve(response());
    }}}},
  };
  context.window = context;
  vm.runInNewContext(source, context, {filename: 'academy-ios.js'});
  return {context, messages, external, errors, listeners, original};
}

function anchorEvent(href, filename = '') {
  const anchor = {href, getAttribute(name) { return name === 'href' ? href : name === 'download' ? filename : null; }};
  anchor.closest = selector => selector === 'a[download]' ? anchor : null;
  return {target: anchor, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }};
}

async function nextTurn() { await new Promise(resolve => setImmediate(resolve)); }

test('Unicode JSON requests and responses use real web primitives', async () => {
  const b = browser({reply: () => Promise.resolve(response(JSON.stringify({note: 'مرحبا, Merveille — café 🌍'}), 201,
    {'Content-Type': 'application/json; charset=utf-8', 'X-Academy': 'saved'}))});
  const originalConstructors = [b.context.Request, b.context.Headers, b.context.Response];
  const payload = {note: 'Résumé — こんにちは 🌍'};
  const result = await b.context.fetch('/api/notes?tag=caf%C3%A9#fragment', {method: 'POST',
    headers: new Headers({'Content-Type': 'application/json'}), body: JSON.stringify(payload)});
  assert.ok(result instanceof Response);
  assert.equal(result.status, 201);
  assert.equal(result.headers.get('x-academy'), 'saved');
  assert.equal(result.url, 'academy://localhost/api/notes?tag=caf%C3%A9#fragment');
  assert.deepEqual(await result.json(), {note: 'مرحبا, Merveille — café 🌍'});
  assert.equal(b.messages.length, 1);
  assert.equal(b.messages[0].path, '/api/notes?tag=caf%C3%A9');
  assert.equal(b.messages[0].method, 'POST');
  assert.equal(b.messages[0].headers['content-type'], 'application/json');
  assert.deepEqual(JSON.parse(Buffer.from(b.messages[0].bodyBase64, 'base64').toString('utf8')), payload);
  assert.equal(b.context.Request, originalConstructors[0]);
  assert.equal(b.context.Headers, originalConstructors[1]);
  assert.equal(b.context.Response, originalConstructors[2]);
});

test('Request input with Blob body and Headers is preserved', async () => {
  const b = browser();
  const bytes = Uint8Array.from([0, 255, 1, 128, 65]);
  const input = new Request('academy://localhost/api/workspace/file', {method: 'POST',
    headers: new Headers({'X-File': 'binary'}), body: new Blob([bytes], {type: 'application/octet-stream'})});
  await b.context.fetch(input);
  assert.equal(b.messages[0].method, 'POST');
  assert.equal(b.messages[0].headers['x-file'], 'binary');
  assert.equal(b.messages[0].headers['content-type'], 'application/octet-stream');
  assert.deepEqual(Buffer.from(b.messages[0].bodyBase64, 'base64'), Buffer.from(bytes));
});

test('raw byte DELETE bodies and binary response bodies survive unchanged', async () => {
  const bytes = Uint8Array.from([0, 254, 255, 195, 169]);
  const b = browser({reply: () => Promise.resolve({status: 200, headers: {'Content-Type': 'application/octet-stream'},
    bodyBase64: Buffer.from(bytes).toString('base64')})});
  const result = await b.context.fetch('/api/file', {method: 'DELETE', body: bytes});
  assert.equal(b.messages[0].method, 'DELETE');
  assert.deepEqual(Buffer.from(b.messages[0].bodyBase64, 'base64'), Buffer.from(bytes));
  assert.deepEqual(Buffer.from(await result.arrayBuffer()), Buffer.from(bytes));
});

test('Request init overrides follow standard Request behavior', async () => {
  const b = browser();
  const request = new Request('academy://localhost/api/notes', {method: 'POST', body: 'old'});
  await b.context.fetch(request, {body: 'new — café', headers: {'X-Change': 'yes'}});
  assert.equal(Buffer.from(b.messages[0].bodyBase64, 'base64').toString(), 'new — café');
  assert.equal(b.messages[0].headers['x-change'], 'yes');
});

test('HEAD and bodyless statuses construct valid Response objects', async () => {
  for (const [method, status] of [['HEAD', 200], ['GET', 204], ['GET', 205], ['GET', 304]]) {
    const b = browser({reply: () => Promise.resolve(response('ignored body', status, {'Content-Length': '12'}))});
    const result = await b.context.fetch('/api/check', {method});
    assert.equal(result.status, status);
    assert.equal(await result.text(), '');
    assert.equal(result.headers.get('content-length'), '12');
  }
});

test('remote origins, lookalikes, ports and credentialed URLs never use privileged bridge', async () => {
  const b = browser();
  const targets = ['https://example.org/api/notes', '//example.org/api/notes', 'academy://evil/api',
    'academy://localhost.evil/api', 'academy://localhost:8000/api', 'academy://person@localhost/api',
    'http://localhost/api', 'academy://localhost/api\\unsafe'];
  for (const target of targets) await b.context.fetch(target, {headers: {'X-Original': 'yes'}});
  assert.equal(b.messages.length, 0);
  assert.equal(b.external.length, targets.length);
  assert.deepEqual(b.external.map(call => call[0]), targets);
});

test('external Request is handed to original fetch untouched', async () => {
  const b = browser();
  const request = new Request('https://example.org/path', {method: 'POST', body: 'external'});
  const init = {cache: 'no-store'};
  await b.context.fetch(request, init);
  assert.equal(b.external[0][0], request);
  assert.equal(b.external[0][1], init);
  assert.equal(request.bodyUsed, false);
  assert.equal(b.messages.length, 0);
});

test('an externally loaded document never receives this privileged shim', async () => {
  const b = browser({href: 'https://example.org/index.html'});
  assert.equal(b.context.fetch, b.original);
  await b.context.fetch('academy://localhost/api/notes');
  assert.equal(b.messages.length, 0);
  assert.equal(b.listeners.click, undefined);
});

test('an already aborted request never reaches native code', async () => {
  const b = browser();
  const abort = new AbortController(); abort.abort();
  await assert.rejects(b.context.fetch('/api/notes', {signal: abort.signal}), error => error.name === 'AbortError');
  assert.equal(b.messages.length, 0);
});

test('abort rejects an in-flight fetch and ignores a late native reply', async () => {
  let finish;
  const b = browser({reply: () => new Promise(resolve => { finish = resolve; })});
  const abort = new AbortController();
  const pending = b.context.fetch('/api/notes', {signal: abort.signal});
  await nextTurn();
  assert.equal(b.messages.length, 1);
  abort.abort();
  await assert.rejects(pending, error => error.name === 'AbortError');
  finish(response('late'));
  await nextTurn();
  assert.equal(b.messages.length, 1);
});

test('abort during streamed body reading cancels it without native dispatch', async () => {
  let cancelled = false;
  const b = browser();
  const stream = new ReadableStream({cancel() { cancelled = true; }});
  const abort = new AbortController();
  const pending = b.context.fetch('/api/notes', {method: 'POST', body: stream, duplex: 'half', signal: abort.signal});
  await nextTurn(); abort.abort();
  await assert.rejects(pending, error => error.name === 'AbortError');
  await nextTurn();
  assert.equal(cancelled, true);
  assert.equal(b.messages.length, 0);
});

test('unsupported local methods and invalid native replies fail cleanly', async () => {
  const b = browser();
  await assert.rejects(b.context.fetch('/api/notes', {method: 'PUT'}), /method is unavailable/);
  assert.equal(b.messages.length, 0);
  for (const reply of [{status: 0}, {status: 200, bodyBase64: '@@invalid'}]) {
    const broken = browser({reply: () => Promise.resolve(reply)});
    await assert.rejects(broken.context.fetch('/api/notes'), /Invalid Academy response/);
  }
});

test('Blob URL download uses native share with Unicode bytes and filename', async () => {
  const b = browser();
  const text = 'مرحبا — learner notes 🌍';
  const url = URL.createObjectURL(new Blob([text], {type: 'text/plain;charset=utf-8'}));
  try {
    const event = anchorEvent(url, 'Résumé-notes.txt');
    await b.listeners.click(event);
    assert.equal(event.defaultPrevented, true);
    assert.equal(b.messages.length, 1);
    assert.equal(b.messages[0].action, 'share');
    assert.equal(b.messages[0].filename, 'Résumé-notes.txt');
    assert.equal(b.messages[0].mimeType, 'text/plain;charset=utf-8');
    assert.equal(Buffer.from(b.messages[0].dataBase64, 'base64').toString('utf8'), text);
  } finally { URL.revokeObjectURL(url); }
});

test('local download anchors call native download with rooted path and query', async () => {
  const b = browser();
  const event = anchorEvent('/api/backup?source=ios#ignored', '../saved/academy-backup.zip');
  await b.listeners.click(event);
  assert.equal(event.defaultPrevented, true);
  assert.equal(b.messages[0].action, 'download');
  assert.equal(b.messages[0].path, '/api/backup?source=ios');
  assert.equal(b.messages[0].filename, 'academy-backup.zip');
});

test('external downloads and already prevented clicks retain browser behavior', async () => {
  const b = browser();
  const external = anchorEvent('https://example.org/report.pdf', 'report.pdf');
  await b.listeners.click(external);
  assert.equal(external.defaultPrevented, false);
  const prevented = anchorEvent('/api/backup', 'backup.zip'); prevented.defaultPrevented = true;
  await b.listeners.click(prevented);
  assert.equal(b.messages.length, 0);
});

test('native export failures show a dismissible role-alert banner with safe text', async () => {
  const detail = '<img src=x onerror=alert(1)> Finish the current export first.';
  const b = browser({reply: () => Promise.reject(new Error(detail))});
  await b.listeners.click(anchorEvent('/api/backup', 'backup.zip'));
  const banner = b.context.document.getElementById('academy-export-error');
  assert.ok(banner);
  assert.equal(banner.attributes.role, 'alert');
  assert.equal(banner.attributes['aria-live'], 'assertive');
  assert.equal(b.context.document.getElementById('academy-export-error-text').textContent, 'Export failed. ' + detail);
  assert.equal(banner.children[0].tagName, 'span');
  assert.equal(banner.children[1].textContent, 'Dismiss');
  assert.equal(b.errors.length, 1);
  banner.children[1].onclick();
  assert.equal(b.context.document.getElementById('academy-export-error'), null);
});

test('a new export attempt clears the previous inline error', async () => {
  let fail = true;
  const b = browser({reply: () => fail ? Promise.reject('Export temporarily unavailable.') : Promise.resolve({ok: true})});
  await b.listeners.click(anchorEvent('/api/backup', 'backup.zip'));
  assert.ok(b.context.document.getElementById('academy-export-error'));
  fail = false;
  await b.listeners.click(anchorEvent('/api/backup', 'backup.zip'));
  assert.equal(b.context.document.getElementById('academy-export-error'), null);
});

test('clipboard fallback copies Unicode through native bridge', async () => {
  const b = browser();
  await b.context.navigator.clipboard.writeText('Résumé — مرحبا 🌍');
  assert.equal(b.messages[0].action, 'copy');
  assert.equal(b.messages[0].text, 'Résumé — مرحبا 🌍');
});

test('an existing clipboard API stays untouched', async () => {
  const clipboard = {writeText: async () => undefined};
  const b = browser({navigator: {clipboard}});
  assert.equal(b.context.navigator.clipboard, clipboard);
  await clipboard.writeText('existing API');
  assert.equal(b.messages.length, 0);
});

test('without a native handler the standard fetch and clipboard remain unchanged', async () => {
  const b = browser({noBridge: true});
  assert.equal(b.context.fetch, b.original);
  assert.equal(b.context.navigator.clipboard, undefined);
  assert.equal(b.listeners.click, undefined);
});
