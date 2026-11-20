"""Rebuild a figure script when its sources or data change; optionally serve a live preview."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

_SKIP = {"__pycache__", ".git", "node_modules"}

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>polyplot watch</title>
<style>body{margin:0;background:#f4f4f6;font:13px sans-serif;color:#222}
header{padding:8px 16px;background:#fff;border-bottom:1px solid #ddd}
main{display:flex;flex-wrap:wrap;gap:16px;padding:16px}
figure{margin:0;background:#fff;box-shadow:0 1px 3px #0002}
img{display:block;max-width:calc(100vw - 32px)}figcaption{padding:4px 8px;color:#666}
</style></head><body><header>polyplot watch &mdash; <span id="s">waiting</span></header><main id="m"></main>
<script>
let seen={};
async function tick(){
  try{
    const st=await (await fetch('/state')).json();
    const m=document.getElementById('m');
    for(const [p,t] of Object.entries(st.files)){
      let f=document.getElementById(p);
      if(!f){f=document.createElement('figure');f.id=p;
        f.innerHTML='<img><figcaption>'+p.split('/').pop()+'</figcaption>';m.appendChild(f);}
      if(seen[p]!==t){seen[p]=t;f.querySelector('img').src='/file?p='+encodeURIComponent(p)+'&t='+t;}
    }
    document.getElementById('s').textContent=st.status;
  }catch(e){document.getElementById('s').textContent='disconnected';}
}
setInterval(tick,700);tick();
</script></body></html>"""


def _py_files(root: Path):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _SKIP and not d.startswith(".")]
        for f in files:
            if f.endswith(".py"):
                yield Path(dirpath) / f


def _mtimes(paths):
    out = {}
    for p in paths:
        try:
            out[str(p)] = os.stat(p).st_mtime_ns
        except FileNotFoundError:
            out[str(p)] = None
    return out


class _State:
    def __init__(self):
        self.outputs = []
        self.status = "starting"
        self.lock = threading.Lock()


def _serve(state, port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            with state.lock:
                outs = [p for p in state.outputs if p.endswith(".png")]
                status = state.status
            if u.path == "/":
                return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            if u.path == "/state":
                files = {p: m for p, m in _mtimes(outs).items() if m}
                return self._send(200, json.dumps({"files": files, "status": status}).encode(),
                                  "application/json")
            if u.path == "/file":
                p = parse_qs(u.query).get("p", [""])[0]
                if p in outs and Path(p).exists():
                    return self._send(200, Path(p).read_bytes(), "image/png")
            self._send(404, b"not found", "text/plain")

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"polyplot watch: preview at http://127.0.0.1:{port}/", flush=True)
    return srv


def watch(script, *, overlay=False, serve=None, interval=0.5):
    script = Path(script).resolve()
    state = _State()
    if serve is not None:
        _serve(state, serve)
    manifest = Path(tempfile.mkstemp(prefix="polyplot-", suffix=".jsonl")[1])
    watched = {}

    def build():
        manifest.write_text("")
        cmd = [sys.executable, "-m", "polyplot.cli", "build", str(script), "--cache"]
        if overlay:
            cmd.append("--overlay")
        with state.lock:
            state.status = "building"
        t0 = time.time()
        rc = subprocess.run(cmd, env={**os.environ, "POLYPLOT_MANIFEST": str(manifest)}).returncode
        files, outs = {script}, []
        for line in manifest.read_text().splitlines():
            e = json.loads(line)
            files.update(Path(p) for p in e["sources"] + e["deps"])
            outs.extend(e["outputs"])
        files.update(_py_files(script.parent))
        with state.lock:
            if outs:
                state.outputs = outs
            state.status = (f"built {time.strftime('%H:%M:%S')} in {time.time() - t0:.1f} s"
                            + ("" if rc == 0 else " (check errors)" if rc == 1 else " (failed)"))
        return _mtimes(files)

    try:
        watched = build()
        print("polyplot watch: waiting for changes (ctrl-c to stop)", flush=True)
        while True:
            time.sleep(interval)
            now = _mtimes(watched)
            new_py = {str(p) for p in _py_files(script.parent)} - set(watched)
            if now != watched or new_py:
                time.sleep(0.2)
                changed = [Path(p).name for p in now if now[p] != watched.get(p)] + \
                          [Path(p).name for p in new_py]
                print(f"\npolyplot watch: changed {', '.join(sorted(set(changed)))}", flush=True)
                watched = build()
    except KeyboardInterrupt:
        return 0
    finally:
        manifest.unlink(missing_ok=True)
