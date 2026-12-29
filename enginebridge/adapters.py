"""Subscription CLIs only. No SDK, HTTP endpoint or API-key discovery."""
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from .core import ACCOUNT_VAR, env_file


def clean_environment(route):
    env = {k: v for k, v in os.environ.items() if not any(s in k.upper() for s in
           ('API_KEY', 'AUTH_TOKEN', 'BASE_URL', 'OPENAI_', 'ANTHROPIC_', 'OPENROUTER_', 'CLAUDE_CODE_', 'CLAUDECODE', 'MODEL_PROVIDER', 'CODEX_HOME', 'CLAUDE_CONFIG_DIR'))}
    # The ambient account never wins: only the account resolved in the route is used.
    if route.get('conta_home'):
        env[ACCOUNT_VAR[route['motor']]] = route['conta_home']
    return env


# Text only: every agent tool off. Checked against a fake local model on 29/12/2026 (codex-cli 0.180.0): before this
# list the model could still spawn sub-agents. Same list as rede-inema-pro/agente/codex.mjs.
CODEX_OFF = ('shell_tool', 'unified_exec', 'view_image', 'code_mode', 'code_mode_host', 'apps', 'plugins', 'remote_plugin', 'hooks', 'browser_use',
             'browser_use_external', 'in_app_browser', 'computer_use', 'image_generation', 'multi_agent', 'multi_agent_v2', 'goals', 'sleep_tool', 'tool_suggest')
CODEX_TEXT_ITEMS = {'agent_message', 'reasoning', 'error'}   # any other item is a tool, known or new


def command(route):
    if route['motor'] == 'codex':
        args = [route['binario'], 'exec', '--ephemeral', '--no-subagents', '--web-search', 'disabled', '--ignore-user-config', '--ignore-rules',
                '--skip-git-repo-check', '--json', '-s', 'read-only', '-m', route['modelo'],
                '-c', 'approval_policy="never"', '-c', 'forced_login_method="chatgpt"', '-c', 'model_provider="openai"']
        for feature in CODEX_OFF:
            args.extend(['--disable', feature])
        if route['esforco']:
            args.extend(['-c', 'model_reasoning_effort=' + json.dumps(route['esforco'])])
        return args + ['-']
    args = [route['binario'], '-p', '--output-format', 'json', '--model', route['modelo'], '--tools', '',
            '--safe-mode', '--restricted', '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}',
            '--setting-sources', '', '--no-session-persistence']
    if route['esforco']:
        args += ['--effort', route['esforco']]
    return args


def anota_consumo(saida, modelo, home, quem):
    """Consumo do codex efêmero para o painel do v3 (wifi/gasto-tokens). Sem o anotador na máquina, não faz nada."""
    try:
        pasta = os.path.expanduser('~/projetos/wifi/gasto-tokens')
        if pasta not in sys.path:
            sys.path.append(pasta)
        from anota_codex import anotar
        anotar(saida, modelo, home, quem)
    except Exception:
        pass


# Real `codex exec --json` refusals (24/12/2026) carry only `message`, no `code`. Read from the failure event only,
# never from model text. Curly or straight apostrophe.
CODEX_QUOTA = re.compile(r"^\s*(?:you['\u2019]ve hit your (?:usage|weekly|daily|\d+-hour) limit|your workspace is out of credits)", re.I)


def parse_output(engine, raw, returncode):
    try:
        if engine == 'claude':
            data = json.loads(raw)
            if returncode == 0 and data.get('type') == 'result' and not data.get('is_error'):
                return {'status': 'ok', 'texto': data.get('result', '')}
            # Only an explicit machine-readable rejection allows fallback.
            # Real Claude Code format (16/11/2026): top-level api_error* fields, result carries the
            # human message ("You've hit your weekly limit · resets ..."), terminal_reason api_error.
            if data.get('is_error') is True and data.get('terminal_reason') == 'api_error':
                if data.get('api_error') == 'usage_limit_reached':
                    return {'status': 'quota', 'sem_execucao': True}
                if data.get('api_error_status') == 429 or data.get('api_error_type') == 'rate_limit_error':
                    return {'status': 'rate_limit', 'sem_execucao': True}
            code = data.get('error', {}).get('type') if isinstance(data.get('error'), dict) else None
            if code in {'rate_limit_error', 'usage_limit_reached'} and not data.get('result'):
                return {'status': 'rate_limit' if code == 'rate_limit_error' else 'quota', 'sem_execucao': True}
        else:
            events = [json.loads(line) for line in raw.splitlines() if line.strip()]
            texts, completed, effect = [], False, False
            failure = last_error = None
            for event in events:
                item = event.get('item', {})
                if item.get('type') and item['type'] not in CODEX_TEXT_ITEMS:
                    effect = True
                if event.get('type') == 'item.completed' and item.get('type') == 'agent_message':
                    texts.append(item.get('text', ''))
                if event.get('type') == 'turn.completed':
                    completed = True
                if event.get('type') == 'turn.failed':
                    failure = event.get('error', {})
                if event.get('type') == 'error':
                    last_error = {'message': event.get('message')}
            if effect:
                return {'status': 'ferramenta-inesperada'}
            if returncode == 0 and completed and failure is None:
                return {'status': 'ok', 'texto': '\n'.join(texts)}
            failure = failure or last_error  # a refusal may stop at `error`, with no turn.failed
            if isinstance(failure, dict) and not texts and not completed:
                code, message = failure.get('code'), str(failure.get('message') or '')
                if code == 'usage_limit_reached' or CODEX_QUOTA.match(message):
                    return {'status': 'quota', 'sem_execucao': True, 'motivo': message[:300]}
                if code == 'rate_limit_exceeded':
                    return {'status': 'rate_limit', 'sem_execucao': True, 'motivo': message[:300]}
                return {'status': 'erro-incerto', 'motivo': message[:300]}
    except (ValueError, AttributeError, TypeError):
        pass
    # Human error messages are deliberately not classified by substring.
    return {'status': 'erro-incerto'}


def run_text(route, prompt):
    if not Path(route['binario']).is_file():
        return {'status': 'binario-ausente'}
    with tempfile.TemporaryDirectory(prefix='enginebridge-') as cwd:
        # Temporary files bound memory use; bounded prompt and result protect callers.
        if len(prompt.encode()) > 1_000_000:
            return {'status': 'entrada-excessiva'}
        try:
            with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
                proc = subprocess.Popen(command(route), stdin=subprocess.PIPE, stdout=output, stderr=errors,
                                        cwd=cwd, env=clean_environment(route), start_new_session=True)
                try:
                    proc.communicate(prompt.encode(), timeout=route['timeout'])
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.communicate()
                    return {'status': 'timeout-incerto'}
                output.seek(0, 2)
                if output.tell() > 8_000_000:
                    return {'status': 'saida-excessiva'}
                output.seek(0)
                raw = output.read().decode('utf-8', errors='replace')
                if route['motor'] == 'codex':
                    anota_consumo(raw, route['modelo'], route.get('conta_home'), 'exb')
                return parse_output(route['motor'], raw, proc.returncode)
        except OSError:
            return {'status': 'erro-local'}
