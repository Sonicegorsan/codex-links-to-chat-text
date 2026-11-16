import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import unittest
from unittest.mock import patch

from fragment_links.core import navigate

TARGET = {"thread_id": "00000000-0000-4000-8000-000000000001", "message_id": "msg_test", "quote": "Visible 😀"}


class CdpNavigationTests(unittest.TestCase):
    def setUp(self):
        stub=patch('fragment_links.core.verify_message',side_effect=lambda target:target)
        stub.start();self.addCleanup(stub.stop)
    def test_hidden_window_is_restored_without_sending_chat_input(self):
        result = {"status": "navigated", "message_id": TARGET['message_id'], "quote": TARGET['quote']}
        with patch('fragment_links.cdp.request', side_effect=[{'status':'window_hidden'},
                    {'status':'connected','visibility':'visible'}, result]) as request, \
                patch('fragment_links.core.open_chat') as open_chat, patch('fragment_links.core.time.sleep'):
            self.assertEqual(navigate(TARGET), result)
            open_chat.assert_called_once_with(TARGET['thread_id'])
            self.assertEqual([x.args[0] for x in request.call_args_list], ['navigate','status','navigate'])

    def test_hidden_window_is_not_restored_without_open_target(self):
        with patch('fragment_links.cdp.request', return_value={'status':'window_hidden'}), \
                patch('fragment_links.core.open_chat') as open_chat:
            self.assertEqual(navigate(TARGET, open_target=False)['status'], 'window_hidden')
            open_chat.assert_not_called()

    def test_cdp_ack_for_another_quote_is_rejected(self):
        with patch('fragment_links.cdp.request', return_value={'status':'navigated',
                'message_id':TARGET['message_id'],'quote':'Different text'}):
            with self.assertRaisesRegex(RuntimeError, 'did not match'):
                navigate(TARGET)

    def test_historical_archive_install_is_disabled_before_any_write(self):
        result = subprocess.run([sys.executable, '-m', 'fragment_links', 'install',
                                 'absent-plan', 'absent-candidate', 'absent-backup'],
                                capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid choice: 'install'", result.stderr)

    def test_close_command_rejects_an_unrelated_url(self):
        link='http://127.0.0.1:18765/r/'+'a'*32
        calls=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                calls.append(self.path)
                data=json.dumps([{'id':'A'*32,'type':'page','url':link},
                                 {'id':'B'*32,'type':'page','url':'https://example.com'},
                                 {'id':'C'*32,'type':'page','url':link[:-1]+'b'}]).encode()
                self.send_response(200); self.end_headers(); self.wfile.write(data)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                port_file=Path(directory)/'DevToolsActivePort'
                port_file.write_text(str(server.server_port)+'\n')
                script=Path(__file__).parent.parent/'fragment_links/cdp.mjs'
                def run(url):
                    return subprocess.run(['node',str(script)],input=json.dumps({
                        'command':'close-return-tab','port_file':str(port_file),'target':url}),
                        capture_output=True,text=True,timeout=8)
                bad=run('https://example.com')
                self.assertNotEqual(bad.returncode,0)
                self.assertEqual(calls,['/json/list'])
                calls.clear()
                good=run(link)
                self.assertEqual(good.returncode,0,good.stderr)
                self.assertEqual(json.loads(good.stdout)['count'],1)
                self.assertEqual(calls,['/json/list','/json/close/'+'A'*32])
        finally:
            server.shutdown(); server.server_close(); thread.join(2)
