/**
 * api.js — Client HTTP vers le backend FastAPI Jarvis
 * Base URL : window.location.origin (même hôte, port 5000)
 */

const API = {
  base: window.location.origin,

  async get(path) {
    const res = await fetch(this.base + path);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  },

  async post(path, body) {
    const res = await fetch(this.base + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  },

  async del(path) {
    const res = await fetch(this.base + path, { method: 'DELETE' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  },

  // ─── Status ───────────────────────────────────────────────
  status()          { return this.get('/api/status'); },

  // ─── Chat ─────────────────────────────────────────────────
  chat(message)     { return this.post('/api/chat', { message }); },

  // ─── Tests ────────────────────────────────────────────────
  getTests()        { return this.get('/api/tests'); },

  streamTests(onEvent, onDone) {
    return this._sse('/api/tests/run', 'POST', onEvent, onDone);
  },

  streamTest(name, onEvent, onDone) {
    return this._sse(`/api/tests/run/${name}`, 'POST', onEvent, onDone);
  },

  // ─── Audio ────────────────────────────────────────────────
  micStart(duration) { return this.post('/api/mic/start', { duration }); },
  ttsGenerate(text, voice) { return this.post('/api/tts/generate', { text, voice }); },

  // ─── System ───────────────────────────────────────────────
  getLogs(lines = 50) { return this.get(`/api/logs?lines=${lines}`); },
  getMemory()          { return this.get('/api/memory'); },
  clearMemory()        { return this.del('/api/memory'); },

  // ─── Files ────────────────────────────────────────────────
  getFiles()           { return this.get('/api/files'); },
  getFile(name)        { return this.get(`/api/files/${encodeURIComponent(name)}`); },
  writeFile(name, content) { return this.post('/api/files', { name, content }); },
  deleteFile(name)     { return this.del(`/api/files/${encodeURIComponent(name)}`); },

  // ─── SSE helper ───────────────────────────────────────────
  _sse(path, method, onEvent, onDone) {
    const ctrl = new AbortController();

    (async () => {
      try {
        const res = await fetch(this.base + path, {
          method,
          signal: ctrl.signal,
        });
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop();
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                if (data.done) { onDone && onDone(); return; }
                onEvent && onEvent(data);
              } catch (_) {}
            }
          }
        }
        onDone && onDone();
      } catch (err) {
        if (err.name !== 'AbortError') {
          console.error('SSE error:', err);
          // Auto-reconnect après 3s
          setTimeout(() => this._sse(path, method, onEvent, onDone), 3000);
        }
      }
    })();

    return () => ctrl.abort(); // retourne une fonction cancel
  },
};
