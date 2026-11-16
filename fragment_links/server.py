"""Small local HTTP link resolver and MCP stdio facade; standard library only."""
import html
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.request import urlopen, build_opener, ProxyHandler

from . import __version__
from .core import Store, DEFAULT_PORT, bridge_status, navigate, search_history, verify_message


def http_server(store, port=DEFAULT_PORT, navigator=navigate):
    navigation_lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Capability URLs and quotes must not be written to access logs.

        def do_POST(self):
            if self.path!='/control/stop' or not hmac.compare_digest(self.headers.get('Authorization',''), 'Bearer '+store.control_token):
                self.send_error(403); return
            self.send_response(204); self.end_headers()
            threading.Thread(target=self.server.shutdown,daemon=True).start()

        def do_GET(self):
            close_return_url = None
            if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}:
                self.send_error(403); return
            if self.path == "/health":
                content = json.dumps({"service": "codex-fragment-links", "version": __version__,
                                      "store_id":store.identity,"pid":os.getpid()}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
            elif self.path.startswith("/r/"):
                # Do not activate links fetched speculatively by a preview/prefetch client.
                if "prefetch" in (self.headers.get("Sec-Purpose", "") + self.headers.get("Purpose", "")).lower():
                    self.send_response(204); self.end_headers(); return
                try:
                    target = store.get(self.path[3:])
                except (KeyError, ValueError):
                    self.send_error(404); return
                try:
                    with navigation_lock: result = navigator(target)
                except (OSError, RuntimeError, TimeoutError, EOFError, ValueError) as error:
                    result = {"status": "bridge_unavailable", "reason": str(error)}
                success = result.get("status") == "navigated"
                if success and self.headers.get('X-Codex-Fragment-Inline') != '1':
                    close_return_url = f"http://127.0.0.1:{self.server.server_port}{self.path}"
                title = "Открыт исходный фрагмент" if success else "Переход пока недоступен"
                content = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                           f"<title>{title}</title><h2>{title}</h2><blockquote>{html.escape(target['quote'])}</blockquote>"
                           f"<p>{html.escape(result.get('status', 'unknown'))}</p>"
                           + ("<p>Фрагмент найден и подсвечен в исходном чате Codex.</p>" if success else
                              "<p>Откройте репозиторий Codex Links to Chat Text и попросите ИИ выполнить REPAIR.md. "
                              "Ссылка сохранена; создавать её заново не требуется.</p>")).encode("utf-8")
                self.send_response(200 if success else 503)
                self.send_header("Content-Type", "text/html; charset=utf-8")
            else:
                self.send_error(404); return
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            try: self.wfile.write(content); self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError): return
            if close_return_url:
                def close_tab():
                    from .cdp import request
                    request('close-return-tab', close_return_url)
                # Wait until the browser commits this URL; close only this exact return tab.
                timer = threading.Timer(0.6, close_tab)
                timer.daemon = True
                timer.start()
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def ensure_service(store):
    url = f"http://127.0.0.1:{store.port}/health"
    def healthy():
        try:
            with build_opener(ProxyHandler({})).open(url, timeout=1) as response:
                result = json.load(response)
            if (result.get('service'),result.get('version'),result.get('store_id')) != ('codex-fragment-links',__version__,store.identity):
                raise RuntimeError("Link port belongs to another service/version/store; refusing to issue a broken link")
            return True
        except OSError:
            return False
    if healthy():
        return
    kwargs = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
              "env": {**os.environ, "CODEX_FRAGMENT_HOME": str(store.root), "CODEX_LINKS_PLUGIN_RUNTIME": "1"}}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([sys.executable, str(Path(__file__).with_name("__main__.py")), "serve", "--port", str(store.port)], **kwargs)
    for _ in range(30):
        if healthy(): return
        time.sleep(0.1)
    raise RuntimeError("Local link resolver did not start; check the configured port")


TARGET_SCHEMA = {"type": "object", "additionalProperties": False,
    "properties": {"thread_id": {"type": "string"}, "message_id": {"type": "string"},
                   "quote": {"type": "string"}, "occurrence": {"type": "integer", "minimum": 1},
                   "label": {"type": "string", "maxLength": 200}},
    "required": ["thread_id", "message_id", "quote"]}
TOOLS = [
    {"name": "search_history", "description": "Search all persisted user and assistant messages in one local chat. Pages through history without scrolling. Does not submit messages.",
     "inputSchema": {"type": "object", "properties": {"thread_id": {"type": "string"}, "query": {"type": "string"},
                     "role":{"type":"string","enum":["user","assistant"]}, "limit": {"type": "integer", "minimum": 1, "maximum": 30}}, "required": ["thread_id", "query"], "additionalProperties": False},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "create_link", "description": "Save a local return URL to a verified native message. Quote is resolved against rendered text at click time; no synthetic user message is sent.",
     "inputSchema": {"type": "object", "properties": {"target": TARGET_SCHEMA}, "required": ["target"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}},
    {"name": "check_link", "description": "Check a saved message binding without opening a chat, scrolling, focusing or highlighting. Rendered quote matching is deferred until the user clicks the URL.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "prepare_launch", "description": "Prepare a reviewable CDP launch command. Does not change shortcuts, launch or restart Codex.",
     "inputSchema": {"type": "object", "properties": {"executable": {"type": "string"}}, "additionalProperties": False},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "bridge_status", "description": "Read whether the runtime CDP adapter connects to the existing main renderer. Unavailable is not success.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}}
]


def mcp_request(request, store):
    if request.get("id") is None: return None
    rid, method = request["id"], request.get("method")
    try:
        if method == "initialize":
            requested = request.get("params", {}).get("protocolVersion")
            result = {"protocolVersion": requested if requested in {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"} else "2025-11-25",
                      "capabilities": {"tools": {}}, "serverInfo": {"name": "codex-fragment-links", "version": __version__}}
        elif method == "ping": result = {}
        elif method == "tools/list": result = {"tools": TOOLS}
        elif method == "tools/call":
            params = request.get("params") or {}
            if not isinstance(params, dict): raise ValueError("params must be an object")
            args = params.get("arguments") or {}; name = params.get("name")
            if not isinstance(args, dict): raise ValueError("arguments must be an object")
            if name == "search_history": value = search_history(**args)
            elif name == "bridge_status": value = bridge_status()
            elif name == 'prepare_launch':
                from .setup import prepare_launch
                value = prepare_launch(**args)
            elif name == "create_link":
                target = verify_message(args["target"])
                ensure_service(store)
                value = {**store.put(target), "bridge": bridge_status()}
            elif name == "check_link":
                target = verify_message(store.get(args['id']))
                value = {'status':'binding_verified','message_id':target['message_id'],
                         'role':target['role'],'navigation_performed':False,'rendered_quote_check':'deferred_until_user_click'}
            else: raise ValueError("Unknown tool")
            result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}], "structuredContent": value}
        else:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}
        return {"jsonrpc": "2.0", "id": rid, "result": result}
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, TimeoutError, EOFError) as error:
        return {"jsonrpc": "2.0", "id": rid, "result": {"isError": True, "content": [{"type": "text", "text": str(error)}]}}


def stdio(store):
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if not isinstance(request, dict): raise ValueError("Expected an object")
            result = mcp_request(request, store)
        except (ValueError, json.JSONDecodeError) as error:
            result = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(error)}}
        if result is not None:
            print(json.dumps(result, ensure_ascii=False), flush=True)

