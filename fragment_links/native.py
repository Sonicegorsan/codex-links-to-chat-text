"""Bounded, read-only history and narrow fragment navigation over desktop IPC."""
import ctypes
import json
import os
import socket
import struct
import time
import uuid


class DesktopIPC:
    def __init__(self, endpoint=None, timeout=12):
        self.endpoint = endpoint or os.environ.get("CODEX_FRAGMENT_IPC", r"\\.\pipe\codex-ipc")
        self.timeout = timeout
        self.client_id = "initializing-client"

    def __enter__(self):
        if os.name == "nt":
            self.transport = open(self.endpoint, "r+b", buffering=0)
        else:
            if self.endpoint.startswith("\\"):
                raise RuntimeError("Set CODEX_FRAGMENT_IPC to this desktop's Unix IPC socket")
            self.transport = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.transport.settimeout(self.timeout)
            self.transport.connect(self.endpoint)
        try:
            result = self.request("initialize", {"clientType": "codex-fragment-links"}, 0)
            self.client_id = result["result"]["clientId"]
        except BaseException:
            self.transport.close()
            raise
        return self

    def __exit__(self, *exc):
        self.transport.close()

    def write(self, message):
        data = json.dumps(message, ensure_ascii=False).encode("utf-8")
        frame = struct.pack("<I", len(data)) + data
        if os.name == "nt":
            self.transport.write(frame)
        else:
            self.transport.sendall(frame)

    def _read(self, count, deadline):
        result = bytearray()
        while len(result) < count:
            if time.monotonic() >= deadline:
                raise TimeoutError("Desktop IPC timed out; nothing was submitted to chat")
            if os.name == "nt":
                import msvcrt
                available = ctypes.c_ulong()
                kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel.PeekNamedPipe.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                                ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p]
                kernel.PeekNamedPipe.restype = ctypes.c_int
                handle = msvcrt.get_osfhandle(self.transport.fileno())
                if not kernel.PeekNamedPipe(handle, None, 0, None, ctypes.byref(available), None):
                    raise OSError(ctypes.get_last_error(), "Desktop IPC disconnected")
                if not available.value:
                    time.sleep(0.015)
                    continue
                chunk = self.transport.read(min(count - len(result), available.value))
            else:
                self.transport.settimeout(max(0.01, deadline - time.monotonic()))
                chunk = self.transport.recv(count - len(result))
            if not chunk:
                raise EOFError("Desktop IPC closed")
            result.extend(chunk)
        return bytes(result)

    def read(self, deadline=None):
        deadline = deadline or time.monotonic() + self.timeout
        size, = struct.unpack("<I", self._read(4, deadline))
        if not 0 < size <= 128 * 1024 * 1024:
            raise ValueError("Invalid desktop IPC frame size")
        result = json.loads(self._read(size, deadline))
        if result.get("type") == "client-discovery-request":
            self.write({"type": "client-discovery-response", "requestId": result["requestId"],
                        "response": {"canHandle": False}})
        return result

    def request(self, method, params, version=0, target=None):
        request_id = str(uuid.uuid4())
        self.write({"type": "request", "requestId": request_id, "sourceClientId": self.client_id,
                    "method": method, "version": version, "params": params,
                    "timeoutMs": int(self.timeout * 1000), **({"targetClientId": target} if target else {})})
        deadline = time.monotonic() + self.timeout
        while True:
            result = self.read(deadline)
            if result.get("type") == "response" and result.get("requestId") == request_id:
                if result.get("resultType") != "success":
                    raise RuntimeError(result.get("error", "Desktop request failed"))
                return result

    def snapshot(self, thread_id):
        owner = self.request("thread-owner-discovery", {"hostId": "local", "conversationId": thread_id}, 1)
        target = owner["handledByClientId"]
        def follow(value):
            self.write({"type": "broadcast", "method": "thread-stream-following-changed", "version": 1,
                        "sourceClientId": self.client_id, "targetClientIds": [target],
                        "params": {"hostId": "local", "conversationId": thread_id, "following": value}})
        follow(True)
        deadline = time.monotonic() + self.timeout
        try:
            while True:
                event = self.read(deadline)
                params = event.get("params", {})
                change = params.get("change", {})
                if (event.get("method") == "thread-stream-state-changed"
                        and event.get("sourceClientId") == target and params.get("conversationId") == thread_id
                        and change.get("type") == "snapshot"):
                    return change["conversationState"]
        finally:
            follow(False)


def messages(state):
    """Yield real native message IDs, without exporting a full transcript."""
    canonical = state.get("turnHistory", {}).get("history", {}).get("entitiesByKey", {})
    turns = list(canonical.values()) if canonical else state.get("turns", [])
    seen = set()
    for turn in turns:
        for item in turn.get("items", []):
            if item.get("type") != "agentMessage" or item.get("id") in seen:
                continue
            seen.add(item["id"])
            yield {"message_id": item["id"], "text": item.get("text", ""),
                   "turn_id": turn.get("turnId"), "phase": item.get("phase")}

