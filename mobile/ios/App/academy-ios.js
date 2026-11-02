/* Local WKWebView transport. Keep ordinary web primitives and external fetch. */
(function () {
  'use strict';

  const root = window;
  const handler = root.webkit && root.webkit.messageHandlers && root.webkit.messageHandlers.academy;
  const originalFetch = typeof root.fetch === 'function' ? root.fetch.bind(root) : null;
  if (!handler || typeof handler.postMessage !== 'function' || !originalFetch) return;

  function localURL(url) {
    return url.protocol === 'academy:' && url.hostname.toLowerCase() === 'localhost' &&
      !url.port && !url.username && !url.password && !url.pathname.includes('\\');
  }

  let documentURL;
  try { documentURL = new URL(root.location.href); } catch (_) { return; }
  // Do not expose a local privileged transport to an externally loaded page.
  if (!localURL(documentURL)) return;

  function send(message) {
    return Promise.resolve().then(() => handler.postMessage(message));
  }

  function encode(bytes) {
    let binary = '';
    for (let offset = 0; offset < bytes.length; offset += 0x8000) {
      binary += String.fromCharCode.apply(null, bytes.subarray(offset, offset + 0x8000));
    }
    return root.btoa(binary);
  }

  function decode(value) {
    if (typeof value !== 'string') throw new TypeError('Invalid Academy response body.');
    let binary;
    try { binary = root.atob(value); } catch (_) { throw new TypeError('Invalid Academy response encoding.'); }
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index++) bytes[index] = binary.charCodeAt(index);
    return bytes;
  }

  function pathOf(url) { return (url.pathname || '/') + url.search; }

  function abortReason(signal) {
    return signal.reason === undefined ? new DOMException('The operation was aborted.', 'AbortError') : signal.reason;
  }

  function nativeResponse(reply, request) {
    if (!reply || !Number.isInteger(reply.status) || reply.status < 200 || reply.status > 599) {
      throw new TypeError('Invalid Academy response status.');
    }
    const headers = new root.Headers(reply.headers || {});
    const bytes = decode(reply.bodyBase64 === undefined ? '' : reply.bodyBase64);
    const empty = request.method === 'HEAD' || [204, 205, 304].includes(reply.status);
    const response = new root.Response(empty ? null : bytes, {status: reply.status, headers});
    try { Object.defineProperty(response, 'url', {value: request.url, configurable: true}); } catch (_) {}
    return response;
  }

  root.fetch = function (input, init) {
    let url;
    try { url = new URL(input instanceof root.Request ? input.url : String(input), root.location.href); }
    catch (_) { return originalFetch(input, init); }
    if (!localURL(url)) return originalFetch(input, init);

    let request;
    try {
      request = new root.Request(input instanceof root.Request ? input : url.href, init);
      if (!['GET', 'POST', 'HEAD', 'DELETE'].includes(request.method)) {
        throw new TypeError('This Academy request method is unavailable.');
      }
    } catch (error) { return Promise.reject(error); }

    return new Promise((resolve, reject) => {
      const signal = request.signal;
      let settled = false;
      let reader = null;
      function finish(callback, value) {
        if (settled) return;
        settled = true;
        signal.removeEventListener('abort', onAbort);
        callback(value);
      }
      function onAbort() {
        const reason = abortReason(signal);
        if (reader) Promise.resolve(reader.cancel(reason)).catch(() => {});
        finish(reject, reason);
      }
      if (signal.aborted) { onAbort(); return; }
      signal.addEventListener('abort', onAbort, {once: true});

      (async () => {
        let body = new Uint8Array(0);
        if (request.body) {
          const chunks = [];
          let length = 0;
          reader = request.body.getReader();
          try {
            while (!settled) {
              const chunk = await reader.read();
              if (chunk.done) break;
              if (!(chunk.value instanceof Uint8Array)) throw new TypeError('Invalid Academy request body.');
              chunks.push(chunk.value); length += chunk.value.length;
            }
          } finally { reader.releaseLock(); reader = null; }
          if (settled) return;
          body = new Uint8Array(length);
          let offset = 0;
          for (const chunk of chunks) { body.set(chunk, offset); offset += chunk.length; }
        }
        if (settled) return;
        const headers = {};
        request.headers.forEach((value, name) => { headers[name] = value; });
        const reply = await send({action: 'request', path: pathOf(url), method: request.method,
          headers, bodyBase64: encode(body)});
        // Abort rejects the JS fetch; an already-dispatched native write may
        // still finish because this bridge contract has no cancellation action.
        if (!settled) finish(resolve, nativeResponse(reply, request));
      })().catch(error => finish(reject, error));
    });
  };

  function filenameOf(anchor, url) {
    let name = anchor.getAttribute('download');
    if (!name && url.protocol !== 'blob:') {
      try { name = decodeURIComponent(url.pathname.split('/').pop()); } catch (_) {}
    }
    name = String(name || 'mbani-download').split(/[\\/]/).pop().replace(/[\u0000-\u001f\u007f]/g, '').trim();
    return !name || name === '.' || name === '..' ? 'mbani-download' : name.slice(0, 200);
  }

  function clearExportError() {
    const document = root.document;
    const previous = document && document.getElementById && document.getElementById('academy-export-error');
    if (previous) previous.remove();
  }

  function showExportError(error) {
    const document = root.document;
    if (!document || !document.createElement || !(document.body || document.documentElement)) return;
    clearExportError();
    const banner = document.createElement('div');
    banner.id = 'academy-export-error';
    banner.setAttribute('role', 'alert');
    banner.setAttribute('aria-live', 'assertive');
    banner.style.cssText = 'position:fixed;left:12px;right:12px;bottom:16px;z-index:10000;padding:16px;background:#171a1b;color:#f5f5f5;border:2px solid #f2b24a;border-radius:10px;display:flex;align-items:center;gap:16px;font:16px/1.5 system-ui,sans-serif;';
    const message = document.createElement('span');
    message.id = 'academy-export-error-text';
    const detail = typeof error === 'string' ? error : error && typeof error.message === 'string' ? error.message : 'The file could not be exported. Return to the page and try again.';
    message.textContent = 'Export failed. ' + detail.slice(0, 400);
    const dismiss = document.createElement('button');
    dismiss.type = 'button';
    dismiss.textContent = 'Dismiss';
    dismiss.style.cssText = 'min-width:80px;min-height:44px;padding:8px;border:1px solid #f2b24a;background:#171a1b;color:#f5f5f5;border-radius:6px;font:inherit;';
    dismiss.onclick = () => banner.remove();
    banner.append(message, dismiss);
    (document.body || document.documentElement).append(banner);
  }

  if (root.document && typeof root.document.addEventListener === 'function') {
    root.document.addEventListener('click', async event => {
      if (event.defaultPrevented) return;
      const target = event.target && (event.target.closest ? event.target : event.target.parentElement);
      const anchor = target && target.closest && target.closest('a[download]');
      if (!anchor) return;
      let url;
      try { url = new URL(anchor.getAttribute('href') || anchor.href, root.location.href); } catch (_) { return; }
      if (url.protocol !== 'blob:' && !localURL(url)) return;
      event.preventDefault();
      clearExportError();
      try {
        const filename = filenameOf(anchor, url);
        if (url.protocol === 'blob:') {
          const response = await originalFetch(url.href);
          if (!response.ok) throw new Error('The download could not be read.');
          const blob = await response.blob();
          await send({action: 'share', filename, dataBase64: encode(new Uint8Array(await blob.arrayBuffer())),
            mimeType: blob.type || response.headers.get('Content-Type') || 'application/octet-stream'});
        } else {
          await send({action: 'download', path: pathOf(url), filename});
        }
      } catch (error) {
        showExportError(error);
        if (root.console && typeof root.console.error === 'function') root.console.error('Academy download failed.', error);
      }
    }, true);
  }

  if (root.navigator && (!root.navigator.clipboard || typeof root.navigator.clipboard.writeText !== 'function')) {
    const clipboard = {writeText(text) { return send({action: 'copy', text: String(text)}).then(() => undefined); }};
    try { Object.defineProperty(root.navigator, 'clipboard', {value: clipboard, configurable: true}); }
    catch (_) {
      try { root.navigator.clipboard = clipboard; } catch (_) {}
    }
  }
})();
