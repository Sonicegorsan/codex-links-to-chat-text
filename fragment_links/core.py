import hashlib
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sqlite3
import time
import uuid
import subprocess
import sys

from .native import DesktopIPC, messages

DEFAULT_PORT = 18765


def state_dir():
    if os.environ.get("CODEX_FRAGMENT_HOME"):
        return Path(os.environ["CODEX_FRAGMENT_HOME"]).expanduser().resolve()
    base = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    return base / "codex-fragment-links"


def validate_target(target):
    if set(target) - {"thread_id", "message_id", "quote", "occurrence", "label", "role", "turn_id", "turn_cursor"}:
        raise ValueError("Unknown target fields")
    if str(uuid.UUID(target.get("thread_id", ""))) != target["thread_id"]:
        raise ValueError("A real canonical thread UUID is required")
    if not re.fullmatch(r"(?:msg_[A-Za-z0-9_-]{1,160}|item-[1-9][0-9]{0,15}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})", target.get("message_id", "")):
        raise ValueError("A real message ID is required")
    if target.get('role', 'assistant') not in {'assistant','user'}:
        raise ValueError('Invalid message role')
    if target.get('turn_id') is not None: uuid.UUID(target['turn_id'])
    if target.get('turn_cursor') is not None and (not isinstance(target['turn_cursor'],str) or len(target['turn_cursor'])>8000):
        raise ValueError('Invalid history cursor')
    quote = target.get("quote")
    if not isinstance(quote, str) or not quote.strip() or len(quote) > 16000:
        raise ValueError("Quote must contain 1–16000 characters")
    occurrence = target.get("occurrence")
    if occurrence is not None and (type(occurrence) is not int or not 1 <= occurrence <= 10000):
        raise ValueError("occurrence must be a positive integer")
    if not isinstance(target.get("label", ""), str) or len(target.get("label", "")) > 200:
        raise ValueError("label must be at most 200 characters")
    return dict(target)


class Store:
    def __init__(self, root=None, port=DEFAULT_PORT):
        self.root = Path(root) if root else state_dir()
        self.root.mkdir(parents=True, exist_ok=True)
        self.port = port
        self.db = self.root / "links.sqlite"
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS links (id TEXT PRIMARY KEY, target TEXT NOT NULL, created REAL NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO metadata VALUES ('store_id', ?)", (uuid.uuid4().hex,))
            self.identity = db.execute("SELECT value FROM metadata WHERE key='store_id'").fetchone()[0]
            db.execute("INSERT OR IGNORE INTO metadata VALUES ('control_token', ?)", (uuid.uuid4().hex+uuid.uuid4().hex,))
            self.control_token=db.execute("SELECT value FROM metadata WHERE key='control_token'").fetchone()[0]
            db.execute("CREATE TABLE IF NOT EXISTS locations (thread TEXT, message TEXT, data TEXT NOT NULL, PRIMARY KEY(thread,message))")

    def remember(self, thread, locations):
        with self.connect() as db:
            db.executemany('INSERT OR REPLACE INTO locations VALUES (?,?,?)',
                [(thread,x['message_id'],json.dumps(x,ensure_ascii=False)) for x in locations])

    def location(self, thread, message):
        with self.connect() as db:
            row=db.execute('SELECT data FROM locations WHERE thread=? AND message=?',(thread,message)).fetchone()
        return json.loads(row[0]) if row else None

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.db, timeout=10)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def put(self, target):
        target = validate_target(target)
        data = json.dumps(target, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        # Random capability URL: no thread IDs, quoted text or machine paths in the URL.
        with self.connect() as db:
            row = db.execute("SELECT id FROM links WHERE target=?", (data,)).fetchone()
            link_id = row[0] if row else uuid.uuid4().hex
            if not row:
                db.execute("INSERT INTO links VALUES (?,?,?)", (link_id, data, time.time()))
        return {"id": link_id, "url": f"http://127.0.0.1:{self.port}/r/{link_id}",
                "target": target, "status": "saved_not_navigated"}

    def get(self, link_id):
        if not re.fullmatch(r"[a-f0-9]{32}", link_id):
            raise ValueError("Invalid link ID")
        with self.connect() as db:
            row = db.execute("SELECT target FROM links WHERE id=?", (link_id,)).fetchone()
        if not row:
            raise KeyError("Link not found")
        return json.loads(row[0])


def persisted_history(thread_id, query='', role=None, message_id=None, store=None):
    from .cdp import request
    store = store or Store()
    cursor=None; seen=set(); hits={}; pages=0
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
        result=request('history', {'thread_id':thread_id,'query':query,'role':role,'message_id':message_id,'cursor':cursor})
        if result.get('status')!='history_page':
            raise RuntimeError('History search unavailable: '+result.get('reason',result.get('status','unknown')))
        store.remember(thread_id,result['locations'])
        hits.update((x['message_id'],x) for x in result['matches']); pages+=result['pages']
        if result['complete'] or (message_id and hits):
            return {'matches':list(hits.values()),'complete':result['complete'],'pages':pages}
        cursor=result['cursor']
        if not cursor or cursor in seen: raise RuntimeError('History cursor did not advance')
        seen.add(cursor)
    raise TimeoutError('Full-history search timed out; no claim of complete coverage')


def search_history(thread_id, query, limit=10, ipc_factory=None, role=None, cursor=None):
    if str(uuid.UUID(thread_id)) != thread_id or not isinstance(query, str) or not query.strip():
        raise ValueError("A thread UUID and a nonempty query are required")
    if type(limit) is not int or not 1 <= limit <= 30:
        raise ValueError("limit must be between 1 and 30")
    if role not in {None,'assistant','user'}: raise ValueError('Invalid role')
    if cursor is not None and (not isinstance(cursor,str) or not cursor or len(cursor)>8000):
        raise ValueError('Invalid history cursor')
    if ipc_factory is None:
        # One bounded renderer batch per tool call. Preserve matches and the next
        # opaque native cursor instead of discarding them at a global timeout.
        from .cdp import request
        result=request('history', {'thread_id':thread_id,'query':query,'role':role,'cursor':cursor})
        if result.get('status')!='history_page':
            raise RuntimeError('History search unavailable: '+result.get('reason',result.get('status','unknown')))
        complete=result['complete']; next_cursor=result['cursor']
        if not complete and (not next_cursor or next_cursor==cursor):
            raise RuntimeError('History cursor did not advance')
        Store().remember(thread_id,result['locations'])
        matches=result['matches']
        return {'thread_id':thread_id,'matches':matches[:limit],'total':len(matches),
                'total_scope':'this batch','matches_truncated':len(matches)>limit,
                'coverage':'terminal history batch' if complete else 'partial history batch; continue with next_cursor',
                'complete':complete,'next_cursor':None if complete else next_cursor,'pages':result['pages'],
                'next_action':'Use a relevant match to create_link, or continue search_history with the same thread/query/role and next_cursor as cursor.'}
    with ipc_factory() as ipc:
        source = list(messages(ipc.snapshot(thread_id)))
    hits = []
    for item in source:
        position = item["text"].casefold().find(query.casefold())
        if position >= 0:
            hits.append({"message_id": item["message_id"], "turn_id": item["turn_id"],
                         "phase": item["phase"], "snippet": item["text"][max(0, position-180):position+len(query)+450]})
    return {"thread_id": thread_id, "matches": hits[:limit], "total": len(hits),
            "coverage": "currently loaded native history; older unloaded pages may be absent",
            "text_format": "Markdown source; rendered quote is resolved by the renderer at navigation time"}


def verify_message(target, ipc_factory=None):
    target = validate_target(target)
    if ipc_factory is None:
        store=Store(); locator=store.location(target['thread_id'],target['message_id'])
        if locator is None:
            result=persisted_history(target['thread_id'],message_id=target['message_id'],store=store)
            locator=next(iter(result['matches']),None)
        if locator is None: raise ValueError('Message absent from persisted history')
        return {**target,**{k:locator[k] for k in ('turn_id','turn_cursor','role')}}
    with ipc_factory() as ipc:
        state = ipc.snapshot(target["thread_id"])
    item = next((m for m in messages(state) if m["message_id"] == target["message_id"]), None)
    if item is None:
        raise ValueError("Message is absent from loaded native history; no ID will be guessed")
    # Do not derive DOM offsets from Markdown. Exact rendering is checked in the host.
    return target


def open_chat(thread_id):
    uri = "codex://threads/" + str(uuid.UUID(thread_id))
    if os.name == "nt":
        os.startfile(uri)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", uri],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def bridge_status(ipc_factory=None):
    if ipc_factory is None:
        from .cdp import request
        return request('status')
    try:
        with ipc_factory(timeout=3) as ipc:
            return {"status": "connected", **ipc.request("fragment-links.status", {}, 0)["result"]}
    except (OSError, RuntimeError, TimeoutError, EOFError) as error:
        return {"status": "bridge_unavailable", "reason": str(error),
                "repair": "Open this repository and ask Codex to follow REPAIR.md"}


def navigate(target, ipc_factory=None, open_target=True):
    origin = None
    if isinstance(target, dict) and '_return_origin' in target:
        target = dict(target)
        origin = target.pop('_return_origin')
    target = validate_target(target)
    if ipc_factory is None:
        from .cdp import request
        target = verify_message(target)
        if origin is not None:
            target['_return_origin'] = origin
        result = request('navigate', target)
        if result.get('status') == 'window_hidden' and open_target:
            # The registered, supported thread URI restores the existing main window.
            # It submits no chat input and does not replace application resources.
            open_chat(target['thread_id'])
            for _ in range(10):
                time.sleep(0.2)
                state = request('status')
                if state.get('visibility') == 'visible':
                    result = request('navigate', target)
                    break
        if result.get('status') == 'navigated' and (result.get('quote') != target['quote']
                or result.get('message_id') != target['message_id']):
            raise RuntimeError('Renderer acknowledgement did not match the requested passage')
        return result
    def request():
        with ipc_factory(timeout=8) as ipc:
            return ipc.request("fragment-links.navigate", target, 0)["result"]
    try:
        result = request()
    except RuntimeError as error:
        if str(error) != "no-client-found" or not open_target:
            raise
        # Supported existing thread URI; no input is submitted and no process is restarted.
        open_chat(target["thread_id"])
        result = None
        for _ in range(4):
            time.sleep(0.35)
            try:
                result = request(); break
            except RuntimeError as retry_error:
                if str(retry_error) != "no-client-found":
                    raise
        if result is None:
            return {"status": "bridge_unavailable", "reason": "No mounted renderer accepted the target"}
    if result.get("status") != "navigated":
        return result
    if result.get("quote") != target["quote"] or result.get("message_id") != target["message_id"]:
        raise RuntimeError("Renderer acknowledgement did not match the requested passage")
    return result


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()
