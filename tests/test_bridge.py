import copy
import json
import multiprocessing
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import yaml
from enginebridge import Bridge, BridgeError
from enginebridge.adapters import clean_environment, command, parse_output, run_text
from enginebridge.state import State


ROOT = Path(__file__).resolve().parents[1]


def claim(path, queue):
    queue.put(State(path).acquire('shared', 10))


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = self.root / 'models.env'
        self.env.write_text('INEMA_CODEX_EXECUTOR=central-codex\nINEMA_CODEX_EXECUTOR_EFFORT=medium\nINEMA_CLAUDE_EXECUTOR=central-claude\nINEMA_CLAUDE_EXECUTOR_EFFORT=low\n')
        self.cfg = yaml.safe_load((ROOT / 'config/enginebridge.yaml').read_text())
        self.cfg['modelos_env'] = str(self.env)
        # A escolha ao vivo (`prefer`, botão do painel) muda o yaml real; os testes partem sempre do Codex.
        self.cfg['global']['motor_preferido'] = 'codex'
        self.cfg['global']['alternativas'] = ['claude', 'codex']
        self.cfg['motores']['codex'].pop('conta_env')
        self.cfg['motores']['claude'].pop('conta_env')
        self.path = self.root / 'policy.yaml'
        self.db = self.root / 'state.sqlite'
        self.save()
        self.b = Bridge(self.path, self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def save(self):
        self.path.write_text(yaml.safe_dump(self.cfg, sort_keys=False))

    def resolved(self):
        return self.b.resolve('consumidor-python', 'roteiro')

    def test_central_source_and_per_engine_effort(self):
        routes = self.resolved()['rotas']
        self.assertEqual([(r['modelo'], r['esforco']) for r in routes], [('central-codex', 'medium'), ('central-claude', 'low')])

    def test_profile_is_explicit_exception(self):
        r = self.b.resolve('demonstracao', 'roteiro')['rotas'][0]
        self.assertEqual(r['modelo'], 'gpt-6.1-sol')

    def test_global_switch_and_pin(self):
        self.cfg['global']['motor_preferido'] = 'claude'
        self.save()
        self.assertEqual(self.resolved()['rotas'][0]['motor'], 'claude')
        self.assertEqual(self.b.resolve('demonstracao', 'roteiro')['rotas'][0]['motor'], 'codex')
        with self.assertRaises(BridgeError):
            self.b.resolve('demonstracao', 'roteiro', motor='claude')

    def test_stage_effort_overrides_level(self):
        step = self.cfg['projetos']['consumidor-python']['etapas']['roteiro']
        step['esforco'] = 'high'
        self.save()
        self.assertEqual({r['esforco'] for r in self.resolved()['rotas']}, {'high'})
        step['esforco'] = 'xhigh'
        self.save()
        with self.assertRaises(BridgeError):
            self.resolved()

    def test_stage_timeout_overrides_global(self):
        self.cfg['projetos']['consumidor-python']['etapas']['roteiro']['timeout'] = 900
        self.save()
        self.assertTrue(all(r['timeout'] == 900 for r in self.resolved()['rotas']))
        self.cfg['projetos']['consumidor-python']['etapas']['roteiro']['timeout'] = 5000
        self.save()
        with self.assertRaises(BridgeError):
            self.resolved()

    def test_unknown_stage_and_profile_fail_closed(self):
        with self.assertRaises(BridgeError):
            self.b.resolve('unknown', 'script')
        self.cfg['projetos']['demonstracao']['etapas']['roteiro']['perfil'] = 'typo'
        self.save()
        with self.assertRaises(BridgeError):
            self.b.resolve('demonstracao', 'roteiro')

    def test_api_cannot_be_enabled_by_config(self):
        self.cfg['motores']['openrouter']['habilitado'] = True
        self.cfg['global'].update(motor_preferido='openrouter', alternativas=[])
        self.save()
        with self.assertRaises(BridgeError):
            self.resolved()

    def test_snapshot_keeps_model_but_honors_urgent_block(self):
        snapshot = self.resolved()
        self.env.write_text(self.env.read_text().replace('central-codex', 'new-model'))
        seen = []
        def run(r, p):
            seen.append(r['modelo'])
            return {'status': 'ok', 'texto': 'valid'}
        self.b.execute(snapshot, 'text', runner=run)
        self.assertEqual(seen, ['central-codex'])
        State(self.db).block('codex-principal')
        result = self.b.execute(snapshot, 'text', runner=run)
        self.assertEqual(result['rota']['motor'], 'claude')

    def test_disabled_route_applies_to_snapshot(self):
        snapshot = self.resolved()
        self.cfg['motores']['codex']['habilitado'] = False
        self.save()
        result = self.b.execute(snapshot, 'text', runner=lambda r, p: {'status': 'ok', 'texto': 'ok'})
        self.assertEqual(result['rota']['motor'], 'claude')

    def test_account_drift_refused(self):
        snap = self.resolved()
        env = self.root / 'account.env'
        env.write_text('CODEX_HOME=/another-account')
        self.cfg['motores']['codex']['conta_env'] = str(env)
        self.save()
        with self.assertRaisesRegex(BridgeError, 'Conta alterada'):
            self.b.execute(snap, 'text')

    def claude_account(self, folder):
        env = self.root / 'claude-account.env'
        env.write_text(f'CLAUDE_CONFIG_DIR={folder}\nCONTA=x\n' if folder else 'CONTA=nei\n')
        self.cfg['motores']['claude']['conta_env'] = str(env)
        self.save()
        return env

    def test_claude_account_drift_refused(self):
        self.claude_account('/home/u/.claude-inematds')
        snap = self.resolved()
        self.claude_account(None)
        calls = []
        def run(r, p):
            calls.append(r['motor'])
            return {'status': 'quota', 'sem_execucao': True}
        with self.assertRaisesRegex(BridgeError, 'Conta alterada'):
            self.b.execute(snap, 'text', runner=run)
        self.assertEqual(calls, ['codex'])

    def test_claude_route_uses_resolved_account_not_ambient(self):
        self.claude_account('/home/u/.claude-inematds')
        route = self.resolved()['rotas'][1]
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': '/home/u/.claude-outra'}):
            env = clean_environment(route)
        self.assertEqual(env['CLAUDE_CONFIG_DIR'], '/home/u/.claude-inematds')
        self.claude_account(None)
        with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': '/home/u/.claude-outra'}):
            env = clean_environment(self.resolved()['rotas'][1])
        self.assertNotIn('CLAUDE_CONFIG_DIR', env)

    def test_quota_pool_follows_account(self):
        # Same names as openpcbotv3 and ia_motor.py: one lock per account for every consumer.
        self.assertEqual(self.resolved()['rotas'][1]['quota_pool'], 'claude:' + str(Path.home() / '.claude'))
        self.claude_account('/home/u/.claude-inematds')
        snap = self.resolved()
        self.assertEqual(snap['rotas'][1]['quota_pool'], 'claude:/home/u/.claude-inematds')
        # Cooldown of the other login does not hold this one.
        State(self.db).cooldown('claude:' + str(Path.home() / '.claude'), 300)
        self.b.block('codex')
        ok = lambda r, p: {'status': 'ok', 'texto': 'ok'}
        self.assertEqual(self.b.execute(snap, 'text', runner=ok)['rota']['motor'], 'claude')
        # A refusal recorded by another system (v3, cron) holds the bridge too.
        State(self.db).cooldown('claude:/home/u/.claude-inematds', 300)
        with self.assertRaises(BridgeError):
            self.b.execute(snap, 'text', runner=ok)

    def test_block_reaches_every_account_and_consumer(self):
        self.claude_account('/home/u/.claude-inematds')
        state = State(self.db)
        state.cooldown('claude:/home/u/.claude', 1)  # known account, not the current one
        for name in ('claude', 'claude-principal'):
            self.b.block(name)
            for key in ('claude-principal', 'claude:/home/u/.claude', 'claude:/home/u/.claude-inematds'):
                self.assertTrue(state.blocked(key), key)
            self.b.block(name, False)
            self.assertFalse(any(r['blocked'] for r in state.status()))
        # Old name of one account still works and lands on the shared key.
        self.b.block('claude-principal:claude-inematds')
        self.assertEqual([r['pool'] for r in state.status() if r['blocked']], ['claude:' + str(Path.home() / '.claude-inematds')])

    def test_quota_fallback_persists_and_does_not_need_llm(self):
        calls = []
        def run(r, p):
            calls.append(r['motor'])
            return {'status': 'quota', 'sem_execucao': True} if r['motor'] == 'codex' else {'status': 'ok', 'texto': 'ok'}
        snap = self.resolved()
        self.b.execute(snap, 'same prompt', runner=run)
        Bridge(self.path, self.db).execute(snap, 'same prompt', runner=run)
        self.assertEqual(calls, ['codex', 'claude', 'claude'])

    def test_exhausted_routes_say_why(self):
        snap = self.resolved()
        snap['rotas'] = snap['rotas'][:1]                      # stage without alternative, like zelador/revisar
        run = lambda r, p: {'status': 'quota', 'sem_execucao': True, 'motivo': "You've hit your usage limit."}
        with self.assertRaisesRegex(BridgeError, r"esgotadas.*codex: quota \(You've hit your usage limit"):
            self.b.execute(snap, 'text', runner=run)
        with self.assertRaisesRegex(BridgeError, 'codex: pool-indisponivel'):   # still suspended
            self.b.execute(snap, 'text', runner=run)

    def test_shared_pool_blocks_other_model(self):
        snap = self.resolved()
        snap['rotas'][1]['quota_pool'] = snap['rotas'][0]['quota_pool']
        calls = []
        def run(r, p):
            calls.append(r['modelo'])
            return {'status': 'quota', 'sem_execucao': True}
        # Same pool identity in live policy too.
        self.cfg['motores']['claude']['quota_pool'] = 'codex-principal'
        self.save()
        with self.assertRaises(BridgeError):
            self.b.execute(snap, 'text', runner=run)
        self.assertEqual(len(calls), 1)

    def test_uncertain_local_content_errors_do_not_fallback(self):
        for status in ['timeout-incerto', 'erro-local', 'erro-incerto', 'quota']:
            calls = []
            def run(r, p):
                calls.append(r['motor'])
                return {'status': status}
            with self.assertRaises(BridgeError):
                self.b.execute(self.resolved(), 'text', runner=run)
            self.assertEqual(len(calls), 1)

    def test_validator_refusal_no_retry(self):
        calls = []
        def run(r, p):
            calls.append(r['motor'])
            return {'status': 'ok', 'texto': 'wrong-format'}
        with self.assertRaises(BridgeError):
            self.b.execute(self.resolved(), 'text', runner=run, validator=lambda t: False)
        self.assertEqual(len(calls), 1)

    def test_pool_atomic_across_processes(self):
        State(self.db)
        queue = multiprocessing.Queue()
        workers = [multiprocessing.Process(target=claim, args=(self.db, queue)) for _ in range(4)]
        for w in workers:
            w.start()
        for w in workers:
            w.join(10)
            self.assertEqual(w.exitcode, 0)
        owners = [queue.get(timeout=2) for _ in workers]
        self.assertEqual(sum(x is not None for x in owners), 1)

    def test_expired_cooldown_recovery_and_owner_release(self):
        state = State(self.db)
        state.cooldown('pool', 10)
        self.assertIsNone(state.acquire('pool', 5))
        with state.connect() as db:
            db.execute('UPDATE pools SET until=0')
        owner = state.acquire('pool', 5)
        state.release('pool', 'wrong-owner')
        self.assertIsNone(state.acquire('pool', 5))
        state.release('pool', owner)
        self.assertIsNotNone(state.acquire('pool', 5))

    def test_cli_and_shell_consumer_use_same_resolution(self):
        env = dict(os.environ, ENGINEBRIDGE_CONFIG=str(self.path))
        p = subprocess.run([sys.executable, '-m', 'enginebridge', 'resolve', '--project', 'consumidor-python', '--stage', 'roteiro'], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)['rotas'], self.resolved()['rotas'])

    def test_fake_binary_integration(self):
        binary = self.root / 'fake-codex'
        binary.write_text('#!/usr/bin/env python3\nimport json,sys\np=sys.stdin.read()\nprint(json.dumps({"type":"item.completed","item":{"type":"agent_message","text":"reply:"+p}}))\nprint(json.dumps({"type":"turn.completed"}))\n')
        binary.chmod(0o700)
        route = self.resolved()['rotas'][0]
        route['binario'] = str(binary)
        self.assertEqual(run_text(route, 'nonce')['texto'], 'reply:nonce')

    def test_timeout_actual_process(self):
        binary = self.root / 'slow'
        binary.write_text('#!/usr/bin/env python3\nimport time\ntime.sleep(15)\n')
        binary.chmod(0o700)
        route = self.resolved()['rotas'][0]
        route.update(binario=str(binary), timeout=1)
        start = time.monotonic()
        self.assertEqual(run_text(route, 'text')['status'], 'timeout-incerto')
        self.assertLess(time.monotonic() - start, 4)

    def test_no_api_credentials_or_shell_substitution(self):
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'test-secret', 'OPENAI_BASE_URL': 'bad', 'CLAUDE_CODE_USE_BEDROCK': '1'}):
            env = clean_environment(self.resolved()['rotas'][0])
        self.assertNotIn('ANTHROPIC_API_KEY', env)
        self.assertNotIn('OPENAI_BASE_URL', env)
        self.assertNotIn('CLAUDE_CODE_USE_BEDROCK', env)
        self.assertIn('forced_login_method="chatgpt"', command(self.resolved()['rotas'][0]))

    def test_codex_text_only_has_no_agent_tools(self):
        args = command(self.resolved()['rotas'][0])
        off = {args[i + 1] for i, x in enumerate(args) if x == '--disable'}
        self.assertLessEqual({'shell_tool', 'view_image', 'multi_agent_v2', 'sleep_tool', 'plugins', 'hooks'}, off)
        self.assertIn('--no-subagents', args)
        self.assertEqual(args[args.index('--web-search') + 1], 'disabled')

    @unittest.skipUnless(os.environ.get('EXB_SONDA_CODEX') == '1', 'EXB_SONDA_CODEX=1: needs the installed codex and node')
    def test_installed_codex_offers_no_agent_tool(self):
        repo = Path(__file__).resolve().parents[1]
        r = subprocess.run(['node', str(repo / 'tests/sonda_codex.mjs'), str(repo)], capture_output=True, text=True, timeout=40)
        d = json.loads(r.stdout)
        # `exec` is listed but its host is off; the rest only talks to a person, who does not exist here.
        self.assertLessEqual(set(d['diretas']), {'functions.' + x for x in ('exec', 'wait', 'request_user_input_async', 'send_message_to_user_async')})
        self.assertIn('code-mode host is disabled', d['exec'])

    def test_any_codex_tool_item_invalidates_the_answer(self):
        def raw(kind):
            return '\n'.join(json.dumps(e) for e in ({'type': 'item.completed', 'item': {'type': kind}},
                             {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'x'}}, {'type': 'turn.completed'}))
        for kind in ('command_execution', 'mcp_tool_call', 'web_search', 'file_change', 'tool_call', 'future_tool'):
            self.assertEqual(parse_output('codex', raw(kind), 0)['status'], 'ferramenta-inesperada', kind)
        for kind in ('reasoning', 'error'):
            self.assertEqual(parse_output('codex', raw(kind), 0)['status'], 'ok', kind)

    def test_invalid_effort_refused_not_translated(self):
        self.cfg['perfis']['codex-principal']['esforco'] = 'max'
        self.save()
        with self.assertRaises(BridgeError):
            self.b.resolve('demonstracao', 'roteiro')

    def test_parser_does_not_treat_prose_as_quota(self):
        self.assertEqual(parse_output('codex', 'quota reached', 1)['status'], 'erro-incerto')
        data = json.dumps({'type': 'turn.failed', 'error': {'code': 'usage_limit_reached'}})
        self.assertEqual(parse_output('codex', data, 1)['status'], 'quota')
        prefix = json.dumps({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'partial'}})
        self.assertEqual(parse_output('codex', prefix + '\n' + data, 1)['status'], 'erro-incerto')

    def test_real_codex_refusals_are_quota(self):
        # Real `codex exec --json` output, 24/12/2026 (two accounts): no `code`, only `message`; curly apostrophe.
        for msg in ('You\u2019ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit '
                    'https://chatgpt.com/settings/usage to purchase more credits or try again at Dec 25th, 2026 3:24 AM.',
                    'Your workspace is out of credits. Add credits to continue.'):
            raw = '\n'.join(json.dumps(e) for e in ({'type': 'thread.started', 'thread_id': 't'}, {'type': 'turn.started'},
                                                    {'type': 'error', 'message': msg}, {'type': 'turn.failed', 'error': {'message': msg}}))
            r = parse_output('codex', raw, 1)
            self.assertEqual((r['status'], r['sem_execucao']), ('quota', True), msg)
            said = json.dumps({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': msg}})
            self.assertEqual(parse_output('codex', said + '\n' + json.dumps({'type': 'turn.completed'}), 0)['status'], 'ok')
            self.assertEqual(parse_output('codex', said + '\n' + raw, 1)['status'], 'erro-incerto')
        only_error = json.dumps({'type': 'error', 'message': "You've hit your weekly limit."})
        self.assertEqual(parse_output('codex', only_error, 1)['status'], 'quota')
        prose = json.dumps({'type': 'turn.failed', 'error': {'message': "You've hit your context limit"}})
        self.assertEqual(parse_output('codex', prose, 1)['status'], 'erro-incerto')
        warned = only_error + '\n' + json.dumps({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'oi'}}) + \
            '\n' + json.dumps({'type': 'turn.completed'})
        self.assertEqual(parse_output('codex', warned, 0)['status'], 'ok')
        other = parse_output('codex', json.dumps({'type': 'turn.failed', 'error': {'message': 'stream disconnected'}}), 1)
        self.assertEqual((other['status'], other['motivo']), ('erro-incerto', 'stream disconnected'))
        self.assertNotIn('sem_execucao', other)

    def test_real_claude_weekly_limit_is_quota(self):
        # Real Claude Code rejection, 16/11/2026 (r7ex critic); account ids removed.
        real = json.dumps({'type': 'result', 'subtype': 'success', 'is_error': True, 'api_error_status': 429,
                           'api_error_type': 'rate_limit_error', 'api_error_origin': 'first_party',
                           'api_error': 'usage_limit_reached', 'terminal_reason': 'api_error', 'num_turns': 1,
                           'result': "You've hit your weekly limit · resets 9pm (America/Sao_Paulo)"})
        self.assertEqual(parse_output('claude', real, 1)['status'], 'quota')
        ok = json.dumps({'type': 'result', 'is_error': False, 'result': "You've hit your weekly limit"})
        self.assertEqual(parse_output('claude', ok, 0)['status'], 'ok')


if __name__ == '__main__':
    unittest.main()
