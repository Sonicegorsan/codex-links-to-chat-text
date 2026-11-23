import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from fragment_links.core import Store, persisted_history, search_history, verify_message, validate_target
from fragment_links.server import http_server, ensure_service, mcp_request

THREAD='00000000-0000-4000-8000-000000000001'
USER='00000000-0000-4000-8000-000000000002'

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        env=patch.dict(os.environ,{'CODEX_FRAGMENT_HOME':self.temp.name});env.start();self.addCleanup(env.stop)

    def test_full_search_paginates_both_roles_and_locators_survive_reopen(self):
        a={'message_id':'msg_old','turn_id':THREAD,'turn_cursor':'first','role':'assistant','snippet':'old'}
        b={'message_id':USER,'turn_id':THREAD,'turn_cursor':'second','role':'user','snippet':'old request'}
        pages=[{'status':'history_page','matches':[a],'locations':[a],'pages':12,'cursor':'next','complete':False},
               {'status':'history_page','matches':[b],'locations':[b],'pages':1,'cursor':None,'complete':True}]
        with patch('fragment_links.cdp.request',side_effect=pages) as request:
            result=search_history(THREAD,'old')
            self.assertFalse(result['complete']);self.assertEqual(result['matches'],[a])
            result=search_history(THREAD,'old',cursor=result['next_cursor'])
        self.assertTrue(result['complete']);self.assertEqual(result['total'],1)
        self.assertEqual(result['matches'],[b]);self.assertIsNone(result['next_cursor'])
        self.assertEqual(request.call_args_list[1].args[1]['cursor'],'next')
        target=verify_message({'thread_id':THREAD,'message_id':USER,'quote':'old request'})
        self.assertEqual(target['role'],'user');self.assertEqual(target['turn_cursor'],'second')

    def test_empty_partial_batch_is_resumable_and_does_not_navigate(self):
        page={'status':'history_page','matches':[],'locations':[],'pages':12,'cursor':'next','complete':False}
        with patch('fragment_links.cdp.request',return_value=page) as request:
            result=search_history(THREAD,'missing',cursor='prior')
            self.assertFalse(result['complete']);self.assertEqual(result['next_cursor'],'next')
            self.assertEqual(result['total'],0)
            request.assert_called_once()
            self.assertEqual(request.call_args.args[0],'history')
            self.assertEqual(request.call_args.args[1]['cursor'],'prior')
        with patch('fragment_links.cdp.request',return_value=page),self.assertRaisesRegex(RuntimeError,'did not advance'):
            search_history(THREAD,'missing',cursor='next')

    def test_stuck_cursor_is_an_error_not_complete_history(self):
        page={'status':'history_page','matches':[],'locations':[],'pages':1,'cursor':'stuck','complete':False}
        with patch('fragment_links.cdp.request',return_value=page),self.assertRaisesRegex(RuntimeError,'did not advance'):
            persisted_history(THREAD,'absent')

    def test_mcp_create_and_check_cannot_navigate_and_old_open_tool_is_rejected(self):
        store=Store();target={'thread_id':THREAD,'message_id':USER,'quote':'My text'}
        verified={**target,'role':'user','turn_id':THREAD,'turn_cursor':'first'}
        def call(name,args):
            return mcp_request({'id':1,'method':'tools/call','params':{'name':name,'arguments':args}},store)['result']
        with patch('fragment_links.server.verify_message',return_value=verified), \
             patch('fragment_links.server.ensure_service'),patch('fragment_links.server.bridge_status',return_value={}), \
             patch('fragment_links.server.navigate',side_effect=AssertionError('No automatic navigation')) as navigate:
            link=call('create_link',{'target':target})['structuredContent']
            checked=call('check_link',{'id':link['id']})['structuredContent']
            self.assertFalse(checked['navigation_performed'])
            self.assertEqual(checked['status'],'binding_verified')
            self.assertTrue(call('open_link',{'id':link['id']})['isError'])
            navigate.assert_not_called()

    def test_same_version_wrong_database_is_rejected(self):
        a=Store(Path(self.temp.name)/'a');server=http_server(a,0)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            b=Store(Path(self.temp.name)/'b',port=server.server_port)
            with self.assertRaisesRegex(RuntimeError,'store'): ensure_service(b)
            ensure_service(Store(a.root,port=server.server_port))
        finally:server.shutdown();server.server_close();worker.join(2)

    def test_existing_link_is_immutable_and_uuid_user_id_is_valid(self):
        store=Store();target={'thread_id':THREAD,'message_id':USER,'quote':'My text'}
        link=store.put(target);store.remember(THREAD,[{'message_id':USER,'role':'user'}])
        self.assertEqual(Store().get(link['id']),target)
        self.assertEqual(Store().identity,store.identity)
        with self.assertRaises(ValueError):validate_target({**target,'message_id':'bad"selector'})

    def test_legacy_ids_are_supported_but_not_guessed(self):
        target={'thread_id':THREAD,'message_id':'item-1','quote':'Original request'}
        self.assertEqual(validate_target(target)['message_id'],'item-1')
        for invalid in ['item-0','item--1','item-1"]','item-anything']:
            with self.assertRaises(ValueError):validate_target({**target,'message_id':invalid})
