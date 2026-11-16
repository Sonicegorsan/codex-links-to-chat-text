"""Owned background processes and optional Windows logon task. Never starts Codex."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.request import build_opener, ProxyHandler
from xml.sax.saxutils import escape

from .core import Store, DEFAULT_PORT, state_dir




def hidden():
    return {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}


def run_server(port):
    from .server import http_server
    from .cdp import start_click_watcher
    server=http_server(Store(port=port),port)
    stop=threading.Event()
    def watch():
        child=None
        try:
            while not stop.is_set():
                if child is None or child.poll() is not None:
                    if child is not None: child.stdin.close()
                    try: child=start_click_watcher(port)
                    except (OSError, RuntimeError): child=None
                stop.wait(2)
        finally:
            if child is not None:
                child.stdin.close()
                try: child.wait(timeout=5)
                except subprocess.TimeoutExpired: child.terminate(); child.wait(timeout=5)
    watcher=threading.Thread(target=watch,daemon=True);watcher.start()
    if os.environ.get('CODEX_FRAGMENT_SUPERVISED')=='1':
        def parent_closed():
            try: sys.stdin.buffer.read()
            finally: server.shutdown()
        threading.Thread(target=parent_closed,daemon=True).start()
    # A plugin connection starts this shared runtime. No Windows logon task is
    # needed: retire after the configured desktop CDP endpoint has been absent
    # for a bounded grace period, allowing short reconnects and app restarts.
    if os.environ.get('CODEX_LINKS_PLUGIN_RUNTIME') == '1':
        def desktop_closed():
            from .setup import cdp_alive
            last_seen = time.monotonic()
            grace = float(os.environ.get('CODEX_LINKS_DISCONNECT_GRACE', '90'))
            while not stop.wait(2):
                if cdp_alive(): last_seen = time.monotonic()
                elif time.monotonic() - last_seen >= grace:
                    server.shutdown(); return
        threading.Thread(target=desktop_closed, daemon=True).start()
    try: server.serve_forever()
    finally: stop.set();server.server_close();watcher.join(7)


def apply_config(path):
    config=json.loads(Path(path).read_text(encoding='utf-8'))
    for name in ('CODEX_HOME','CODEX_FRAGMENT_HOME','CODEX_FRAGMENT_NODE','CODEX_FRAGMENT_CDP_PORT_FILE'):
        if name in config: os.environ[name]=config[name]
    return config

