#!/usr/bin/env python3
"""
transfer.py  -  Plain_HTTP_Server v1.0
LAN text and file transfer via browser.
Run standalone:  python transfer.py
Or import and control via launcher.pyw
"""

import http.server
import json
import os
import threading
import urllib.parse
from datetime import datetime

PORT      = 5000
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
RECV_DIR  = os.path.join(BASE_DIR, "received")
MSG_FILE  = os.path.join(BASE_DIR, "messages.txt")

_messages      = []
_messages_lock = threading.Lock()
_server        = None

# ── Persistence ───────────────────────────────────────────────────────────────

def _load_messages():
    if not os.path.isfile(MSG_FILE):
        return
    with open(MSG_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    _messages.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

def _append_message(msg):
    with open(MSG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(msg) + '\n')

def _wipe_messages():
    open(MSG_FILE, 'w').close()

# ── HTML page (single file — no external assets) ──────────────────────────────

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Plain HTTP Server</title>
<style>
  * { box-sizing: border-box; }
  body {
    font-family: sans-serif;
    max-width: 640px;
    margin: 0 auto;
    padding: 16px;
    background: #f0f0f0;
    color: #111;
  }
  h1  { font-size: 1.3em; margin: 0 0 16px; }
  h3  { margin: 0 0 8px; font-size: 1em; color: #444; }
  .card {
    background: white;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 16px;
    box-shadow: 0 1px 3px rgba(0,0,0,.1);
  }
  textarea {
    width: 100%; height: 80px; padding: 8px;
    border: 1px solid #ccc; border-radius: 4px;
    font-size: 1em; resize: vertical;
  }
  button {
    background: #222; color: white;
    border: none; padding: 8px 18px;
    border-radius: 4px; cursor: pointer;
    font-size: .95em; margin-top: 8px;
  }
  button:hover  { background: #444; }
  button.danger { background: #aa2222; }
  button.danger:hover { background: #cc3333; }
  #drop-zone {
    border: 2px dashed #aaa; border-radius: 6px;
    padding: 28px; text-align: center;
    color: #888; cursor: pointer; transition: all .2s;
  }
  #drop-zone.over { border-color: #222; background: #f8f8f8; color: #222; }
  .note { font-size: .85em; color: #888; margin-top: 6px; min-height: 1.2em; }
  .msg {
    background: #f9f9f9;
    border-left: 3px solid #222;
    padding: 8px 10px; margin-bottom: 6px;
    border-radius: 0 4px 4px 0; font-size: .92em;
  }
  .msg-meta  { color: #888; font-size: .8em; margin-bottom: 2px; }
  .msg-text  { white-space: pre-wrap; word-break: break-word; }
  .file-row  {
    display: flex; justify-content: space-between;
    align-items: center; padding: 6px 0;
    border-bottom: 1px solid #eee; font-size: .92em;
  }
  .file-row a { color: #0055cc; text-decoration: none; }
  .file-row a:hover { text-decoration: underline; }
  .empty { color: #aaa; font-size: .9em; font-style: italic; }
  .row   { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
</style>
</head>
<body>

<h1>&#128225; Plain HTTP Server</h1>

<!-- Send Text -->
<div class="card">
  <h3>Send Text</h3>
  <textarea id="txt" placeholder="Type or paste a message..."></textarea>
  <div class="row">
    <button onclick="sendText()">Send</button>
    <span id="txt-note" class="note"></span>
  </div>
</div>

<!-- Send File -->
<div class="card">
  <h3>Send File</h3>
  <div id="drop-zone" onclick="document.getElementById('fpick').click()">
    Drag a file here &nbsp;&mdash;&nbsp; or tap to browse
  </div>
  <input id="fpick" type="file" style="display:none"
         onchange="uploadFile(this.files[0])">
  <div id="file-note" class="note"></div>
</div>

<!-- Received Messages -->
<div class="card">
  <h3>Received Messages</h3>
  <div class="row" style="margin-bottom:8px">
    <button class="danger" onclick="clearMsgs()">Clear All</button>
  </div>
  <div id="messages"><span class="empty">No messages yet.</span></div>
</div>

<!-- Received Files -->
<div class="card">
  <h3>Received Files</h3>
  <div id="files"><span class="empty">No files yet.</span></div>
</div>

<script>
// ── Drag and drop ─────────────────────────────────────────────────────────────
const dz = document.getElementById('drop-zone');
dz.addEventListener('dragover',  e => { e.preventDefault(); dz.classList.add('over'); });
dz.addEventListener('dragleave', ()  => dz.classList.remove('over'));
dz.addEventListener('drop', e => {
  e.preventDefault(); dz.classList.remove('over');
  if (e.dataTransfer.files[0]) uploadFile(e.dataTransfer.files[0]);
});

// ── Send text ─────────────────────────────────────────────────────────────────
async function sendText() {
  const txt = document.getElementById('txt').value.trim();
  if (!txt) return;
  const r = await fetch('/text', { method: 'POST', body: txt });
  if (r.ok) {
    document.getElementById('txt').value = '';
    note('txt-note', 'Sent.', 2000);
    loadMessages();
  }
}

// ── Upload file ───────────────────────────────────────────────────────────────
async function uploadFile(file) {
  if (!file) return;
  note('file-note', 'Uploading ' + file.name + '...');
  const r = await fetch('/upload', {
    method:  'POST',
    headers: { 'X-Filename': encodeURIComponent(file.name) },
    body:    file
  });
  document.getElementById('fpick').value = '';
  if (r.ok) {
    note('file-note', file.name + ' sent.', 3000);
    loadFiles();
  } else {
    note('file-note', 'Upload failed.');
  }
}

// ── Clear messages ────────────────────────────────────────────────────────────
async function clearMsgs() {
  await fetch('/clear', { method: 'POST' });
  loadMessages();
}

// ── Load messages ─────────────────────────────────────────────────────────────
async function loadMessages() {
  const msgs = await fetch('/api/messages').then(r => r.json());
  const div  = document.getElementById('messages');
  if (!msgs.length) {
    div.innerHTML = '<span class="empty">No messages yet.</span>';
    return;
  }
  div.innerHTML = [...msgs].reverse().map(m =>
    '<div class="msg">' +
      '<div class="msg-meta">' + m.time + ' &mdash; from ' + m.sender + '</div>' +
      '<div class="msg-text">' + esc(m.text) + '</div>' +
    '</div>'
  ).join('');
}

// ── Load files ────────────────────────────────────────────────────────────────
async function loadFiles() {
  const files = await fetch('/api/files').then(r => r.json());
  const div   = document.getElementById('files');
  if (!files.length) {
    div.innerHTML = '<span class="empty">No files yet.</span>';
    return;
  }
  div.innerHTML = files.map(f =>
    '<div class="file-row">' +
      '<span>' + esc(f.name) + ' <small style="color:#aaa">from ' + f.sender + '</small></span>' +
      '<a href="/files/' + encodeURIComponent(f.name) + '">Download</a>' +
    '</div>'
  ).join('');
}

function esc(s) {
  return String(s)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function note(id, msg, clearAfter) {
  document.getElementById(id).textContent = msg;
  if (clearAfter) setTimeout(() => {
    document.getElementById(id).textContent = '';
  }, clearAfter);
}

// ── Auto-refresh every 3 seconds ──────────────────────────────────────────────
loadMessages();
loadFiles();
setInterval(() => { loadMessages(); loadFiles(); }, 3000);
</script>
</body>
</html>"""

# ── Request handler ───────────────────────────────────────────────────────────

class _Handler(http.server.BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        pass  # suppress default access log

    # ── GET ───────────────────────────────────────────────────────────────────

    def do_GET(self):
        path = self.path.split('?')[0]

        if path == '/':
            self._send(200, 'text/html; charset=utf-8', HTML.encode())

        elif path == '/api/messages':
            with _messages_lock:
                data = json.dumps(_messages).encode()
            self._send(200, 'application/json', data)

        elif path == '/api/files':
            entries = []
            if os.path.isdir(RECV_DIR):
                for name in sorted(os.listdir(RECV_DIR)):
                    if name.endswith('.meta'):
                        continue
                    sender = 'unknown'
                    meta   = os.path.join(RECV_DIR, name + '.meta')
                    if os.path.isfile(meta):
                        try:
                            with open(meta) as f:
                                sender = json.load(f).get('sender', 'unknown')
                        except Exception:
                            pass
                    entries.append({'name': name, 'sender': sender})
            self._send(200, 'application/json', json.dumps(entries).encode())

        elif path.startswith('/files/'):
            name = os.path.basename(urllib.parse.unquote(path[7:]))
            fpath = os.path.join(RECV_DIR, name)
            if os.path.isfile(fpath):
                with open(fpath, 'rb') as f:
                    data = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Disposition',
                                 f'attachment; filename="{name}"')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self._send(404, 'text/plain', b'Not found')
        else:
            self._send(404, 'text/plain', b'Not found')

    # ── POST ──────────────────────────────────────────────────────────────────

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body   = self.rfile.read(length)
        sender = self.client_address[0]

        if self.path == '/text':
            text = body.decode('utf-8', errors='replace').strip()
            if text:
                msg = {
                    'time':   datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'sender': sender,
                    'text':   text
                }
                with _messages_lock:
                    _messages.append(msg)
                _append_message(msg)
            self._send(200, 'text/plain', b'ok')

        elif self.path == '/upload':
            raw_name = self.headers.get('X-Filename', 'file')
            name     = os.path.basename(urllib.parse.unquote(raw_name))
            os.makedirs(RECV_DIR, exist_ok=True)
            dest = os.path.join(RECV_DIR, name)
            if os.path.exists(dest):
                base, ext = os.path.splitext(name)
                i = 1
                while os.path.exists(os.path.join(RECV_DIR, f"{base}_{i}{ext}")):
                    i += 1
                name = f"{base}_{i}{ext}"
                dest = os.path.join(RECV_DIR, name)
            with open(dest, 'wb') as f:
                f.write(body)
            with open(dest + '.meta', 'w') as f:
                json.dump({'sender': sender}, f)
            self._send(200, 'text/plain', b'ok')

        elif self.path == '/clear':
            with _messages_lock:
                _messages.clear()
            _wipe_messages()
            self._send(200, 'text/plain', b'ok')

        else:
            self._send(404, 'text/plain', b'Not found')

    def _send(self, code, ct, body):
        self.send_response(code)
        self.send_header('Content-Type', ct)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

# ── Server control (called by launcher.pyw) ───────────────────────────────────

def start_server():
    global _server
    os.makedirs(RECV_DIR, exist_ok=True)
    _load_messages()
    _server = http.server.HTTPServer(('', PORT), _Handler)
    _server.serve_forever()

def stop_server():
    global _server
    if _server:
        _server.shutdown()
        _server = None

# ── Standalone entry point ────────────────────────────────────────────────────

if __name__ == '__main__':
    import socket as _socket
    try:
        _ip = _socket.gethostbyname(_socket.gethostname())
    except Exception:
        _ip = '127.0.0.1'
    print(f"Plain HTTP Server v1.0")
    print(f"Open:  http://{_ip}:{PORT}")
    print(f"Files: {RECV_DIR}")
    print("Ctrl+C to stop.")
    try:
        start_server()
    except KeyboardInterrupt:
        print("\nStopped.")
