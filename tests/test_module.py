import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from fragment_links.core import Store, validate_target, search_history, navigate
from fragment_links.native import messages
from fragment_links.server import http_server

THREAD = "00000000-0000-4000-8000-000000000001"
TARGET = {"thread_id": THREAD, "message_id": "msg_test", "quote": "Вернуться 😀"}
class StorageTests(unittest.TestCase):
    def test_saved_url_survives_store_reopen_and_contains_no_private_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Store(tmp).put(TARGET)
            self.assertEqual(Store(tmp).put(TARGET)["id"], first["id"])
            self.assertEqual(Store(tmp).get(first["id"]), TARGET)
            self.assertNotIn(THREAD, first["url"])
            self.assertNotIn("Вернуться", first["url"])

    def test_reject_ambiguous_or_executable_target_fields(self):
        for extra in [{"occurrence": True}, {"occurrence": 0}, {"script": "danger()"}, {"thread_id": "../../x"}]:
            with self.subTest(extra=extra), self.assertRaises((ValueError, AttributeError)):
                validate_target({**TARGET, **extra})

    def test_history_uses_native_ids_and_does_not_derive_markdown_offsets(self):
        state = {"turns": [], "turnHistory": {"history": {"entitiesByKey": {"k": {
            "turnId": "turn1", "items": [{"type": "agentMessage", "id": "msg_test", "text": "**Вернуться 😀**"},
                                        {"type": "userMessage", "id": "user1", "content": []}]}}}}}
        self.assertEqual(list(messages(state))[0]["message_id"], "msg_test")
        class IPC:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def snapshot(self, thread): self.thread = thread; return state
        result = search_history(THREAD, "Вернуться", ipc_factory=IPC)
        self.assertEqual(result["matches"][0]["message_id"], "msg_test")
        self.assertNotIn("startOffset", str(result))

    def test_mismatched_renderer_ack_is_not_success(self):
        class IPC:
            def __init__(self, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def request(self, *args): return {"result": {"status": "navigated", "quote": "wrong", "message_id": "msg_test"}}
        with self.assertRaisesRegex(RuntimeError, "did not match"):
            navigate(TARGET, ipc_factory=IPC, open_target=False)


class ServiceTests(unittest.TestCase):
    def test_link_prefetch_does_not_navigate_and_failure_is_not_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(tmp); link = store.put(TARGET); calls = []
            def navigate_mock(target): calls.append(target); return {"status": "bridge_unavailable"}
            server = http_server(store, 0, navigate_mock)
            worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                request = Request(base + "/r/" + link["id"], headers={"Sec-Purpose": "prefetch"})
                with urlopen(request) as response: self.assertEqual(response.status, 204)
                self.assertEqual(calls, [])
                with self.assertRaises(HTTPError) as caught: urlopen(base + "/r/" + link["id"])
                self.assertEqual(caught.exception.code, 503)
                self.assertEqual(caught.exception.headers['X-Codex-Fragment-Status'], 'bridge_unavailable')
                caught.exception.close()
                self.assertEqual(len(calls), 1)
                with self.assertRaises(HTTPError) as caught: urlopen(base + "/r/../../x")
                self.assertEqual(caught.exception.code, 404)
                caught.exception.close()
            finally:
                server.shutdown(); server.server_close(); worker.join(timeout=2)

    def test_real_stdio_discovery_exposes_no_message_delivery_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            import os
            requests = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
            # Discovery does not need a real resolver. Never claim the live
            # desktop port or attach a test watcher to the user's app.
            code = "import sys;from unittest.mock import patch;from fragment_links.__main__ import main\nsys.argv=['fragment_links','mcp']\nwith patch('fragment_links.server.ensure_service'): main()"
            result = subprocess.run([sys.executable, "-c", code],
                input="".join(json.dumps(r)+"\n" for r in requests), text=True, capture_output=True,
                env={**os.environ, "CODEX_FRAGMENT_HOME": tmp}, timeout=8, check=True)
            replies = [json.loads(line) for line in result.stdout.splitlines()]
            self.assertEqual({t["name"] for t in replies[1]["result"]["tools"]},
                             {"search_history", "create_link", "check_link", "bridge_status", "prepare_launch"})


if __name__ == "__main__": unittest.main()
