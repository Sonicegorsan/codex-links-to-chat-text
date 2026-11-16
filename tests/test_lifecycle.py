import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

class LifecycleTests(unittest.TestCase):
    def test_supervised_worker_exits_when_parent_pipe_closes(self):
        with tempfile.TemporaryDirectory() as tmp:
            env={**os.environ,'CODEX_FRAGMENT_HOME':tmp,'CODEX_FRAGMENT_SUPERVISED':'1',
                 'CODEX_FRAGMENT_NODE':str(Path(tmp)/'absent-node.exe'),
                 'CODEX_FRAGMENT_CDP_PORT_FILE':str(Path(tmp)/'absent-port')}
            child=subprocess.Popen([sys.executable,'-m','fragment_links','serve','--port','0'],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
            try:
                time.sleep(.5);child.stdin.close();child.stdin=None
                out,err=child.communicate(timeout=8)
                self.assertEqual(child.returncode,0,err.decode(errors='replace'))
            finally:
                if child.poll() is None:child.kill();child.wait()
