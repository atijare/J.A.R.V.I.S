import unittest
from unittest.mock import patch

import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.main import app
from backend.supabase_client import SupabaseSession
from backend.conversations.supabase_store import SupabaseConversationStore
from backend.memory.supabase_memory import SupabaseMemoryManager
from backend.agents.jarvis_agent import JarvisAgent

USER_A = '00000000-0000-0000-0000-000000000001'
USER_B = '00000000-0000-0000-0000-000000000002'
CHAT = '10000000-0000-0000-0000-000000000001'
PROJECT = '20000000-0000-0000-0000-000000000001'


class SupabaseTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.response = lambda request: httpx.Response(200, json=[])
        self.url = patch('backend.supabase_client.SUPABASE_URL', 'https://supabase.test')
        self.key = patch('backend.supabase_client.SUPABASE_PUBLISHABLE_KEY', 'sb_publishable_test')
        self.url.start()
        self.key.start()
        self.addCleanup(self.url.stop)
        self.addCleanup(self.key.stop)
        self.factory = patch('backend.supabase_client.SupabaseSession', side_effect=self.new_session)
        self.factory.start()
        self.addCleanup(self.factory.stop)
        self.api = TestClient(app)
        self.addCleanup(self.api.close)

    def transport(self, request):
        self.calls.append(request)
        if request.url.path == '/auth/v1/user':
            token = request.headers['authorization']
            if token not in ('Bearer token-a', 'Bearer token-b'):
                return httpx.Response(401, json={'message': 'secret internal detail'})
            return httpx.Response(200, json={'id': USER_A if token.endswith('token-a') else USER_B})
        return self.response(request)

    def new_session(self, token='token-a'):
        return SupabaseSession(token, transport=httpx.MockTransport(self.transport))

    def verified(self, token='token-a'):
        session = self.new_session(token)
        self.addCleanup(session.close)
        session.verify()
        return session

    def test_all_data_routes_require_signin(self):
        endpoints = [('GET', '/projects', None), ('POST', '/projects', {'name': 'x'}),
                     ('GET', f'/projects/{PROJECT}', None), ('DELETE', f'/projects/{PROJECT}', None),
                     ('GET', '/conversations', None), ('POST', '/conversations', {}),
                     ('GET', f'/conversations/{CHAT}', None), ('DELETE', f'/conversations/{CHAT}', None),
                     ('POST', '/chat', {'message': 'hi'}), ('GET', '/health', None)]
        for method, path, body in endpoints:
            with self.subTest(path=path, method=method):
                self.assertEqual(self.api.request(method, path, json=body).status_code, 401)
        self.assertEqual(self.calls, [])

    def test_invalid_session_never_reaches_database(self):
        r = self.api.get('/projects', headers={'Authorization': 'Bearer expired'})
        self.assertEqual(r.status_code, 401)
        self.assertEqual([c.url.path for c in self.calls], ['/auth/v1/user'])
        self.assertNotIn('secret internal detail', r.text)

    def test_verified_token_and_owner_scope_are_forwarded(self):
        for token, owner in [('token-a', USER_A), ('token-b', USER_B)]:
            r = self.api.get('/projects', headers={'Authorization': f'Bearer {token}'})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(self.calls[-1].headers['authorization'], f'Bearer {token}')
            self.assertEqual(self.calls[-1].headers['apikey'], 'sb_publishable_test')
            self.assertEqual(self.calls[-1].url.params['user_id'], f'eq.{owner}')

    def test_missing_or_foreign_records_return_404(self):
        for method in ['GET', 'DELETE']:
            r = self.api.request(method, f'/conversations/{CHAT}', headers={'Authorization': 'Bearer token-a'})
            self.assertEqual(r.status_code, 404)

    def test_foreign_project_cannot_receive_conversation(self):
        r = self.api.post('/conversations', json={'project_id': PROJECT}, headers={'Authorization': 'Bearer token-a'})
        self.assertEqual(r.status_code, 404)
        self.assertFalse(any(c.method == 'POST' for c in self.calls))

    def test_database_failure_does_not_fall_back_to_local_files(self):
        self.response = lambda request: httpx.Response(500, json={'secret': 'internal'})
        r = self.api.get('/projects', headers={'Authorization': 'Bearer token-a'})
        self.assertEqual(r.status_code, 503)
        self.assertNotIn('internal', r.text)

    def test_bad_ids_are_validation_errors(self):
        r = self.api.get('/projects/not-a-uuid', headers={'Authorization': 'Bearer token-a'})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(len(self.calls), 1)  # verification only

    def test_history_is_chronological_and_limited(self):
        self.response = lambda request: httpx.Response(200, json=[{'content': 'second'}, {'content': 'first'}])
        store = SupabaseConversationStore(self.verified())
        self.assertEqual([r['content'] for r in store.get_messages(CHAT, limit=2)], ['first', 'second'])
        query = self.calls[-1].url.params
        self.assertEqual(query['conversation_id'], f'eq.{CHAT}')
        self.assertEqual(query['order'], 'id.desc')
        self.assertEqual(query['limit'], '2')

    def test_full_history_pages_past_api_limit(self):
        def response(request):
            offset = int(request.url.params.get('offset', 0))
            return httpx.Response(200, json=[{'content': str(i)} for i in range(offset, min(offset + 500, 501))])
        self.response = response
        store = SupabaseConversationStore(self.verified())
        history = store.get_messages(CHAT)
        self.assertEqual(len(history), 501)
        self.assertEqual(history[-1]['content'], '500')

    def test_memory_is_scoped_and_never_loads_local_seed(self):
        self.response = lambda request: httpx.Response(200, json=[{'key': 'timezone', 'value': 'Asia/Tokyo'}]
            if request.headers['authorization'] == 'Bearer token-a' else [])
        with patch('backend.memory.memory_manager.MemoryManager._load_memory', side_effect=AssertionError('local access')):
            a = SupabaseMemoryManager(self.verified('token-a'))
            b = SupabaseMemoryManager(self.verified('token-b'))
            self.assertEqual(a.recall('timezone'), 'Asia/Tokyo')
            self.assertEqual(b.list_facts(), {})
            self.assertIsNone(a.recall('user_name'))
            agent = JarvisAgent('test', memory=a)
            self.assertEqual(agent.tool_registry.date_time_tool.timezone, 'Asia/Tokyo')

    def test_remember_updates_only_requested_fact_and_owner(self):
        import json
        memory = SupabaseMemoryManager(self.verified())
        memory.remember('likes', 'tea')
        request = self.calls[-1]
        payload = json.loads(request.content)
        self.assertEqual(payload['user_id'], USER_A)
        self.assertEqual(payload['key'], 'likes')
        self.assertEqual(request.url.params['on_conflict'], 'user_id,key')
        self.assertIn('resolution=merge-duplicates', request.headers['prefer'])
        self.assertEqual(memory.recall('likes'), 'tea')

    def test_project_context_excludes_current_thread(self):
        self.response = lambda request: httpx.Response(200, json=[
            {'role': 'user', 'content': 'shared', 'created_at': 'now', 'conversations': {'title': 'Sibling'}}])
        rows = SupabaseConversationStore(self.verified()).get_project_context(PROJECT, CHAT)
        self.assertEqual(rows[0]['conversation_title'], 'Sibling')
        self.assertEqual(self.calls[-1].url.params['conversations.project_id'], f'eq.{PROJECT}')
        self.assertEqual(self.calls[-1].url.params['conversation_id'], f'neq.{CHAT}')

    def test_network_failure_returns_safe_503(self):
        def fail(request):
            raise httpx.ConnectError('private URL details', request=request)
        self.response = fail
        r = self.api.get('/projects', headers={'Authorization': 'Bearer token-a'})
        self.assertEqual(r.status_code, 503)
        self.assertNotIn('private URL', r.text)

    def test_configuration_missing_fails_closed(self):
        with patch('backend.supabase_client.SUPABASE_PUBLISHABLE_KEY', ''):
            with self.assertRaises(HTTPException) as error:
                self.new_session()
            self.assertEqual(error.exception.status_code, 503)

    def test_admin_keys_are_rejected(self):
        with patch('backend.supabase_client.SUPABASE_PUBLISHABLE_KEY', 'sb_secret_not-for-user-requests'):
            with self.assertRaises(HTTPException) as error:
                self.new_session()
            self.assertEqual(error.exception.status_code, 503)

    def test_chat_remembers_across_requests_without_sharing_between_accounts(self):
        import json
        chats, messages, memories = {}, [], {}

        def database(request):
            owner = USER_A if request.headers['authorization'] == 'Bearer token-a' else USER_B
            self.assertEqual(request.url.params['user_id'], f'eq.{owner}')
            table = request.url.path.rsplit('/', 1)[-1]
            payload = json.loads(request.content) if request.content else None
            if request.method == 'POST':
                self.assertEqual(payload['user_id'], owner)
            if table == 'memory_facts':
                if request.method == 'POST':
                    memories.setdefault(owner, {})[payload['key']] = payload['value']
                    return httpx.Response(201, json=[payload])
                return httpx.Response(200, json=[{'key': k, 'value': v} for k, v in memories.get(owner, {}).items()])
            if table == 'conversations':
                if request.method == 'POST':
                    chats[owner] = {'id': CHAT if owner == USER_A else PROJECT, 'project_id': None,
                                    'title': 'New conversation', 'user_id': owner}
                    return httpx.Response(201, json=[chats[owner]])
                chat = chats.get(owner)
                if not chat or request.url.params.get('id') != f"eq.{chat['id']}":
                    return httpx.Response(200, json=[])
                if request.method == 'PATCH':
                    chat.update(payload)
                return httpx.Response(200, json=[chat])
            if table == 'messages':
                if request.method == 'POST':
                    payload['created_at'] = 'now'
                    messages.append(payload)
                    return httpx.Response(201, json=[payload])
                rows = [row for row in messages if row['user_id'] == owner]
                if request.url.params.get('order') == 'id.desc':
                    rows = list(reversed(rows))
                return httpx.Response(200, json=rows)
            raise AssertionError('Unexpected database call')

        self.response = database
        headers = {'Authorization': 'Bearer token-a'}
        first = self.api.post('/chat', headers=headers, json={'message': 'Remember that I like tea.'})
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()['conversation_id'], CHAT)
        self.assertIn('tea', first.json()['jarvis_response'])
        second = self.api.post('/chat', headers=headers, json={'message': 'What do you remember about me?', 'conversation_id': CHAT})
        self.assertEqual(second.status_code, 200, second.text)
        self.assertIn('tea', second.json()['jarvis_response'])
        self.assertEqual([row['role'] for row in messages], ['user', 'assistant', 'user', 'assistant'])
        foreign = self.api.post('/chat', headers={'Authorization': 'Bearer token-b'},
                                json={'message': 'What do you remember about me?', 'conversation_id': CHAT})
        self.assertEqual(foreign.status_code, 404)
        other = self.api.post('/chat', headers={'Authorization': 'Bearer token-b'},
                              json={'message': 'What do you remember about me?'})
        self.assertEqual(other.status_code, 200, other.text)
        self.assertNotIn('tea', other.json()['jarvis_response'])
        self.assertNotIn('Sir', other.json()['jarvis_response'])


if __name__ == '__main__':
    unittest.main()
