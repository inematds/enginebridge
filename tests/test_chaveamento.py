"""Vigia de limites (scripts/chaveamento) numa casa falsa: nenhuma conta, serviço ou aviso real é tocado."""
import importlib.machinery
import importlib.util
import json
import os
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/chaveamento'
IA = "versao: 1\netapas:\n  roteiro:\n    # comentário\n    tipo: assinatura\n    motor: claude\n    modelo: claude-opus-5-6\n    esforco: low\n    capacidade: texto\n  capa:\n    tipo: assinatura\n    motor: codex\n    modelo: gpt-6.2-sol\n    esforco: low\n    capacidade: imagem\n"

LOGIN = '{"claudeAiOauth": {"refreshToken": "r"}}'


class Chaveamento(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = h = Path(self.tmp.name)
        self.agora = time.time()
        for k, v in {'MOTOR_TROCA_HOME': str(h), 'MOTOR_TROCA_SECO': '1', 'INEMA_COTA_USO_DIR': str(h / 'uso'), 'INEMA_COTA_DB': str(h / 'cota.sqlite')}.items():
            ant = os.environ.get(k)
            os.environ[k] = v
            self.addCleanup(lambda k=k, ant=ant: os.environ.pop(k, None) if ant is None else os.environ.__setitem__(k, ant))
        self.addCleanup(self.tmp.cleanup)
        arqs = {'projetos/enginebridge/config/enginebridge.yaml': 'global:\n  motor_preferido: claude\n', 'projetos/openpcbotv3/config/agentes-ia.yaml': 'motor: claude  # v3\n',
                'projetos/inemaccbot/.env': 'TOKEN=segredo\nMOTOR_PADRAO=claude\n', 'projetos/aventurasinemavideo/auto/ia.yaml': IA, 'projetos/imobviral/auto/ia.yaml': IA,
                'projetos/wifi/continua/ia.yaml': IA.replace('roteiro', 'retomada').replace('capacidade: texto', 'capacidade: agente'),
                '.config/inema/modelos.env': 'INEMA_CLAUDE_EXECUTOR=claude-opus-5-6\nINEMA_CODEX_EXECUTOR=gpt-6.2-sol\nINEMA_CODEX_EXECUTOR_EFFORT=medium\n',
                '.config/inema/claude-conta.env': 'CONTA=nei\n', '.config/inema/codex-conta.env': f'CODEX_HOME={h}/.codex-2\n',
                '.claude/.credentials.json': LOGIN, '.claude-inematds/.credentials.json': LOGIN, '.codex/auth.json': '{}', '.codex-2/auth.json': '{}', '.codex-tec/auth.json': '{}'}
        for p, t in arqs.items():
            (h / p).parent.mkdir(parents=True, exist_ok=True)
            (h / p).write_text(t)
        (h / 'uso').mkdir()
        car = importlib.machinery.SourceFileLoader('chaveamento_t', str(SCRIPT))
        self.m = m = importlib.util.module_from_spec(importlib.util.spec_from_loader('chaveamento_t', car))
        car.exec_module(m)
        self.avisos, self.reinicios = [], []
        m.avisar = self.avisos.append
        self.pedidos, self.resposta = [], None
        self.pedir_real, m.pedir_uso = m.pedir_uso, self.pedir
        self.usos, self.uso_da = [], lambda c: 'ok'
        self.usar_real, m.usar_conta = m.usar_conta, lambda c: (self.usos.append(c), self.uso_da(c))[1]
        self.inicio = {}
        m.inicio_de = lambda u: self.inicio.get(u)
        m.time.sleep, sono = (lambda s: None), m.time.sleep
        self.addCleanup(setattr, m.time, 'sleep', sono)
        m.mt.reiniciar = lambda u: (self.reinicios.append(list(u)), (list(u), {}))[1]

        def conta(plat, c):
            if plat == 'claude':
                (h / '.config/inema/claude-conta.env').write_text(f'CONTA={c}\n')
            else:
                (h / '.config/inema/codex-conta.env').write_text(f'CODEX_HOME={h}/{m.mt.PASTA_CODEX[c]}\n')
            return ['openpcbotv3']
        m.mt.trocar_conta = conta
        self.config()
        self.claude('nei', 20)
        self.claude('inematds', 30)
        self.codex('inematds', 10)
        self.codex('tec', 40)

    def pedir(self, token):
        self.pedidos.append(token)
        if isinstance(self.resposta, Exception):
            raise self.resposta
        return self.resposta

    def login(self, conta, horas=5):
        (self.h / self.m.PASTA_CLAUDE[conta] / '.credentials.json').write_text(json.dumps({'claudeAiOauth': {'accessToken': 'tok-' + conta, 'refreshToken': 'r', 'expiresAt': (self.agora + horas * 3600) * 1000}}))

    def config(self, **k):
        self.m.CONFIG.write_text(json.dumps({**self.m.PADRAO, 'ligado': True, **k}))

    def claude(self, conta, semana, cinco=0, modelo=0, idade=0, reset=86400):
        iso = lambda s: time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(self.agora + s))
        lim = [{'kind': 'weekly_all', 'percent': semana, 'resets_at': iso(reset)}, {'kind': 'session', 'percent': cinco, 'resets_at': iso(3600)},
               {'kind': 'weekly_scoped', 'percent': modelo, 'resets_at': iso(reset), 'scope': {'model': {'display_name': 'Fable'}}}]
        arq = self.h / 'uso' / f"cc_limits_{os.getuid()}{'' if conta == 'nei' else '_.claude-inematds'}.json"
        arq.write_text(json.dumps({'limits': lim}))
        os.utime(arq, (self.agora - idade,) * 2)

    def codex(self, conta, pct, idade=0):
        arq = self.h / self.m.mt.PASTA_CODEX[conta] / 'sessions/2026/12/26/r.jsonl'
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps({'x': 1}) + '\n{"rate_limits":' + json.dumps({'primary': {'used_percent': pct, 'window_minutes': 10080, 'resets_at': self.agora + 86400}}) + '}\n{"rate_limits":{"limit_id":"premium","primary":null}}\n')
        os.utime(arq, (self.agora - idade,) * 2)

    def rodar(self, depois=0, **k):
        return self.m.Rodada(self.agora + depois, **k).rodar()

    def conta(self, plat='claude'):
        return self.m.mt.contas_escolhidas()[plat]

    def test_folga_nao_faz_nada_e_limite_de_um_modelo_nao_manda(self):
        self.claude('nei', 20, modelo=100)
        self.assertEqual(self.rodar().fez, [])
        self.assertEqual((self.conta(), self.avisos), ('nei', []))

    def test_90_avisa_uma_vez_e_nao_troca(self):
        self.claude('nei', 91)
        self.rodar(); self.rodar(300)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn('91%', self.avisos[0])
        self.assertIn('Claude inematds', self.avisos[0])
        self.assertEqual(self.conta(), 'nei')

    def test_98_troca_para_a_outra_conta_e_volta_quando_renova(self):
        self.claude('nei', 98, reset=7200)
        self.rodar()
        self.assertEqual(self.conta(), 'inematds')
        self.assertEqual(self.reinicios, [['openpcbotv3']])
        self.rodar(600)
        self.assertEqual((self.conta(), len(self.avisos)), ('inematds', 1))
        self.rodar(7300)                       # a janela da nei renovou; a leitura dela é velha
        self.assertEqual((self.conta(), len(self.avisos)), ('nei', 1))
        self.assertNotIn('claude', self.m.ler_estado()['conta'])

    def test_troca_a_mao_vale_mais_que_a_volta(self):
        self.claude('nei', 99, reset=7200)
        self.rodar()
        self.m.mt.trocar_conta('claude', 'nei')     # ainda em 99%: ele quis assim
        self.rodar(300); self.rodar(600)
        self.assertEqual((self.conta(), self.m.ler_estado()['conta']), ('nei', {}))
        self.assertEqual(len([a for a in self.avisos if 'à mão' in a]), 1)
        self.claude('nei', 99, reset=90000)          # renovou e encheu de novo: volta a valer o automático
        self.agora += 7300; self.claude('nei', 99, reset=90000); self.claude('inematds', 30)
        self.rodar()
        self.assertEqual(self.conta(), 'inematds')

    def test_troca_a_mao_reinicia_depois_o_bot_que_estava_ocupado(self):
        self.rodar()
        self.m.mt.trocar_conta('claude', 'inematds')
        self.inicio = {'openpcbotv3': 1, 'inemaccbot': time.time() + 60}   # v3 ainda é o processo antigo; o outro já reiniciou
        self.m.mt.reiniciar = lambda u: (self.reinicios.append(list(u)), ([], {x: 'ocupado' for x in u}))[1]
        self.rodar(300)
        self.assertEqual((self.reinicios, list(self.m.ler_estado()['pendentes'])), ([['openpcbotv3']], ['openpcbotv3']))
        self.inicio['openpcbotv3'] = time.time() + 60
        self.rodar(600)
        self.assertEqual((len(self.reinicios), self.m.ler_estado()['pendentes'], self.conta()), (1, {}, 'inematds'))

    def test_cinco_horas_tambem_manda(self):
        self.claude('nei', 20, cinco=99)
        self.rodar()
        self.assertEqual(self.conta(), 'inematds')

    def test_leitura_velha_nao_prova_folga_mas_a_recusa_troca(self):
        self.claude('nei', 40, idade=7200)
        r = self.rodar()
        self.assertIsNone(r.ativa['claude']['pct'])
        self.assertEqual(r.fez, [])
        with sqlite3.connect(self.h / 'cota.sqlite') as db:
            db.execute('CREATE TABLE pools (pool TEXT PRIMARY KEY, blocked INTEGER DEFAULT 0, until REAL DEFAULT 0, owner TEXT, lease REAL DEFAULT 0)')
            db.execute('INSERT INTO pools(pool, until) VALUES (?, ?)', (f'claude:{self.h}/.claude', self.agora + 9000))
        self.rodar(300)
        self.assertEqual(self.conta(), 'inematds')
        self.assertIn('recusou', self.avisos[0])

    def test_sem_outra_conta_passa_ao_codex_e_volta_igual(self):
        arqs = [p for _, p in self.m._arquivos() if p.exists()]
        antes = {p: p.read_bytes() for p in arqs}
        self.claude('nei', 99, reset=7200); self.claude('inematds', 95)
        # o exb real troca por outro programa; na casa falsa o motor-troca edita a linha
        self.rodar()
        self.assertEqual(self.conta(), 'nei')
        imob = (self.h / 'projetos/imobviral/auto/ia.yaml').read_text()
        self.assertIn('motor: codex\n    modelo: EXECUTOR', imob)
        self.assertIn('MOTOR_PADRAO=codex', (self.h / 'projetos/inemaccbot/.env').read_text())
        self.assertFalse([p for p in self.m.COPIAS.rglob('*') if p.is_file() and b'segredo' in p.read_bytes()])
        self.assertNotIn('segredo', self.m.ESTADO.read_text())
        mexido = self.h / 'projetos/aventurasinemavideo/auto/ia.yaml'
        mexido.write_text(mexido.read_text() + '# mexido depois\n')
        self.claude('nei', 99, reset=7200)
        self.rodar(7300)
        for p in arqs:
            if p != mexido:
                self.assertEqual(p.read_bytes(), antes[p], p)
        self.assertIn('# mexido depois', mexido.read_text())
        self.assertIn('MOTOR_PADRAO=claude', (self.h / 'projetos/inemaccbot/.env').read_text())
        self.assertNotIn('motor', self.m.ler_estado())

    def test_outro_motor_desligado_ou_sem_folga_so_avisa(self):
        self.claude('nei', 99); self.claude('inematds', 95)
        self.config(outro_motor=False)
        self.rodar(); self.rodar(300)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn('Não troquei nada', self.avisos[0])
        self.assertIn('motor: claude', (self.h / 'projetos/imobviral/auto/ia.yaml').read_text())

    # ---- quem confere quando a troca mexe na conferência cruzada (Nei, 29/12/2026) ----
    def papeis(self, critico='codex', revisor='codex', dir_c='', dir_r='', reserva='claude:claude-sonnet-5-6:low'):
        arq = self.h / '.config/inema/modelos.env'
        base = ''.join(l for l in arq.read_text().splitlines(True) if not l.startswith(('INEMA_CRITICO', 'INEMA_REVISOR')))
        arq.write_text(base + f'INEMA_CRITICO_MOTOR={critico}\nINEMA_CRITICO_MODELO=mc\nINEMA_CRITICO_CLAUDE_DIR={dir_c}\nINEMA_CRITICO_RESERVA={reserva}\n'
                       f'INEMA_REVISOR_MOTOR={revisor}\nINEMA_REVISOR_MODELO=mr\nINEMA_REVISOR_CLAUDE_DIR={dir_r}\n')
        return arq.read_bytes()

    def test_troca_de_motor_pergunta_quem_confere_e_nao_grava_nos_papeis(self):
        antes = self.papeis()
        self.claude('nei', 99, reset=7200); self.claude('inematds', 95)
        self.rodar(); self.rodar(300)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn('❓ Quem confere agora? Deixam de ter conferência cruzada: guias, cursos e páginas, vídeos do explicavideos. Ainda sobra um resto em Claude inematds (95% usada)', self.avisos[0])
        self.assertIn('Sem resposta', self.avisos[0])
        self.assertEqual((self.h / '.config/inema/modelos.env').read_bytes(), antes)
        self.claude('nei', 99, reset=7200)
        self.rodar(7300)                       # voltou e ninguém mexeu: silêncio, como antes
        self.assertEqual(len(self.avisos), 1)

    def test_troca_de_motor_sem_conferencia_cruzada_nao_pergunta(self):
        self.papeis(critico='claude', revisor='claude', dir_c='~/.claude-inematds', dir_r='~/.claude-inematds')
        self.claude('nei', 99); self.claude('inematds', 95)
        self.rodar()
        self.assertEqual(len(self.avisos), 1)
        self.assertNotIn('❓', self.avisos[0])   # não era cruzada: não há o que perder

    def test_volta_do_motor_diz_o_que_foi_escolhido_no_meio(self):
        self.papeis()
        self.claude('nei', 99, reset=7200); self.claude('inematds', 95)
        self.rodar()
        escolha = self.papeis(critico='claude')
        self.claude('nei', 99, reset=7200)
        self.rodar(7300)
        self.assertEqual(len(self.avisos), 2)
        self.assertIn('Crítico está em Claude mc, conta do Claude nei, reserva claude:claude-sonnet-5-6:low; antes era Codex mc', self.avisos[1])
        self.assertNotIn('Revisor está', self.avisos[1])
        self.assertEqual((self.h / '.config/inema/modelos.env').read_bytes(), escolha)

    def test_quem_confere_sem_cota_pergunta_mesmo_sem_troca(self):
        self.papeis()
        self.codex('inematds', 99); self.codex('tec', 100)
        self.config(outro_motor=False)
        self.rodar(); self.rodar(300)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn('Não troquei nada', self.avisos[0])
        self.assertIn('Deixam de ter conferência cruzada: guias', self.avisos[0])
        self.assertIn('quando o Codex renovar', self.avisos[0])

    def test_troca_de_conta_pergunta_por_quem_ficou_na_conta_cheia(self):
        antes = self.papeis(dir_r='~/.claude-inematds')
        self.claude('nei', 98, reset=7200)
        self.rodar()
        self.assertEqual(self.conta(), 'inematds')
        self.assertIn('Continuam na Claude nei, que encheu: Crítico (só se o Codex falhar).', self.avisos[0])
        self.assertNotIn('Revisor', self.avisos[0])
        self.assertEqual((self.h / '.config/inema/modelos.env').read_bytes(), antes)

    def test_troca_de_conta_sem_papel_preso_nao_pergunta(self):
        for k in ({'dir_c': '~/.claude-inematds', 'dir_r': '~/.claude-inematds'}, {'reserva': '', 'dir_r': '~/.claude-inematds'}):
            with self.subTest(k):
                self.papeis(**k)
                self.assertEqual(self.m.pergunta_conta('claude', 'nei'), '')
        self.papeis()
        self.codex('inematds', 99)
        self.rodar()                           # conta do Codex: crítico e revisor já seguem a escolha geral
        self.assertEqual(self.conta('codex'), 'tec')
        self.assertNotIn('❓', self.avisos[0])

    def test_papeis_sem_linha_usam_o_padrao_dos_programas(self):
        p = self.m.ler_papeis()
        self.assertEqual((p['critico']['motor'], p['critico']['conta'], p['revisor']['motor'], p['revisor']['conta']), ('claude', 'inematds', 'codex', 'inematds'))

    def test_registro_antigo_sem_papeis_volta_calado(self):
        self.papeis()
        self.claude('nei', 98, reset=7200)
        self.rodar()
        e = self.m.ler_estado(); e['conta']['claude'].pop('papeis'); self.m.gravar_estado(e)
        self.rodar(7300)
        self.assertEqual((self.conta(), len(self.avisos)), ('nei', 1))

    def r7ex(self, motor='claude', fixa='    claude_dir: ~/.claude\n'):
        arq = self.h / 'projetos/r7ex/producao/ia.yaml'
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(f'etapas:\n  critico_plano:\n    tipo: assinatura\n    motor: {motor}\n    modelo: TOPO\n    capacidade: texto\n{fixa}')
        return arq

    def test_etapa_com_conta_escrita_na_conta_cheia_tambem_e_perguntada(self):
        self.papeis(dir_c='~/.claude-inematds', dir_r='~/.claude-inematds'); self.r7ex()
        self.claude('nei', 98, reset=7200)
        self.rodar()
        self.assertIn('Continuam na Claude nei, que encheu: a conferência de plano do r7ex.', self.avisos[0])
        self.assertNotIn('Crítico', self.avisos[0])

    def test_quem_confere_noutra_conta_com_resto_nao_conta_como_perdido(self):
        self.papeis(critico='claude', revisor='claude', dir_c='~/.claude-inematds', dir_r='')
        (self.h / 'projetos/inemaccbot/.env').write_text('MOTOR_PADRAO=codex\n')
        self.claude('nei', 99); self.claude('inematds', 95)
        self.config(outro_motor=False)
        self.rodar()
        self.assertIn('Deixam de ter conferência cruzada: guias, cursos e páginas. Ainda sobra', self.avisos[0])

    def test_conta_de_quem_confere_em_98_ainda_confere(self):
        self.papeis(critico='claude', revisor='claude', dir_c='~/.claude-inematds', dir_r='~/.claude-inematds')
        (self.h / 'projetos/inemaccbot/.env').write_text('MOTOR_PADRAO=codex\n')
        self.config(outro_motor=False)
        self.claude('nei', 99); self.claude('inematds', 98)
        self.rodar()
        self.assertNotIn('❓', self.avisos[0])   # continua cruzada até encher
        self.claude('inematds', 100)
        self.assertIn('Só dá para cruzar de novo quando o Claude renovar', self.m.pergunta_cruzada(self.m.ler_pares(), 'claude', self.rodar(300).s['claude']))

    def test_arquivo_estragado_nao_impede_a_troca_de_motor(self):
        self.papeis(); self.r7ex().write_text('etapas: [1, 2]\n')
        self.assertEqual(list(self.m.ler_pares()), ['guias, cursos e páginas', 'vídeos do explicavideos'])
        self.claude('nei', 99); self.claude('inematds', 95)
        def quebra(*a):
            raise AttributeError('x')
        self.m.pergunta_cruzada = quebra
        self.rodar()
        self.assertIn('Passei os trabalhos para o', self.avisos[0])
        self.assertIn('Não consegui ver quem confere quem', self.avisos[0])
        self.assertTrue(self.reinicios)

    def test_troca_combinada_leva_o_aviso_da_conta(self):
        self.papeis(dir_r='~/.claude-inematds')
        (self.h / 'projetos/inemaccbot/.env').write_text('MOTOR_PADRAO=codex\n')
        self.codex('inematds', 99); self.codex('tec', 99); self.claude('nei', 95)
        self.rodar()
        self.assertEqual(self.conta(), 'inematds')
        self.assertTrue(any('Continuam na Claude nei, que encheu: Crítico' in a for a in self.avisos), self.avisos)

    def test_queda_na_segunda_troca_guarda_o_caminho_de_volta(self):
        self.papeis()
        self.claude('nei', 98, reset=7200)
        self.rodar()
        r = self.m.ler_estado()['conta']['claude']
        e = self.m.ler_estado()
        e['conta']['claude'] = {'de': 'nei', 'volta': r['volta'], 'papeis': r['papeis'], 'para': 'nei', 'em': self.agora + 300, 'anterior': r}
        self.m.gravar_estado(e)                # caiu depois de gravar a intenção e antes de trocar
        self.rodar(600)
        self.assertEqual((self.conta(), self.m.ler_estado()['conta']['claude']), ('inematds', r))

    def test_juiz_da_rede_segue_o_exb_no_cadastro(self):
        def rede():
            r = next(a for a in self.m.mt.agendados() if a['id'] == 'rede-inema')
            return r['motor'], [(e['etapa'], e['motor'], e['motivo']) for e in r['etapas']]
        fixo = ('dúvidas', 'claude', 'fixo no código: rede-inema-pro/agente/duvidas.mjs')
        self.assertEqual(rede(), ('claude', [('juiz', 'claude', 'segue o motor do exb'), fixo]))
        (self.h / 'projetos/enginebridge/config/enginebridge.yaml').write_text('global:\n  motor_preferido: codex\n')
        self.assertEqual(rede(), ('misto', [('juiz', 'codex', 'segue o motor do exb'), fixo]))

    def test_codex_nei_nunca_e_destino(self):
        self.codex('inematds', 99); self.codex('tec', 99); self.codex('nei', 0)
        self.config(outro_motor=False)
        self.rodar()
        self.assertEqual(self.conta('codex'), 'inematds')

    def test_desligado_ou_invalido_nao_age(self):
        self.claude('nei', 100)
        for c in ({'ligado': False}, {'aviso_pct': 98, 'troca_pct': 90}, {'troca_pct': '98'}, {'longos': 'x'}):
            self.config(**c)
            self.assertEqual(self.rodar().fez, [])
        self.assertTrue(self.m.ler_estado()['erro'])
        self.m.CONFIG.unlink()
        self.assertEqual(self.rodar().fez, [])
        self.assertEqual((self.conta(), self.avisos), ('nei', []))

    def test_segurar_longos_so_quando_pedido(self):
        self.claude('nei', 92)
        self.assertIsNone(self.rodar().e['segurar'])
        self.config(longos='segurar')
        self.assertIn('trabalho longo espera', self.rodar().e['segurar'])
        self.claude('nei', 50)
        self.assertIsNone(self.rodar().e['segurar'])

    def test_seco_nao_grava_nem_troca_nem_avisa(self):
        self.claude('nei', 99)
        r = self.rodar(seco=True)
        self.assertEqual(len(r.fez), 1)
        self.assertEqual((self.conta(), self.avisos, self.m.ESTADO.exists()), ('nei', [], False))

    def test_falha_na_troca_avisa_e_nao_registra_troca(self):
        self.claude('nei', 99)
        def quebra(*a):
            raise SystemExit('claude-conta recusou: sem login')
        self.m.mt.trocar_conta = quebra
        self.rodar(); self.rodar(300)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn('não consegui', self.avisos[0])
        self.assertEqual(self.m.ler_estado()['conta'], {})


    def test_volta_que_falha_avisa_e_nao_para_o_resto(self):
        self.claude('nei', 99, reset=7200)
        self.rodar()
        certo = self.m.mt.trocar_conta
        def quebra(plat, c):
            if plat == 'claude':
                raise SystemExit('sem login')
            return certo(plat, c)
        self.m.mt.trocar_conta = quebra
        self.agora += 7300
        self.codex('inematds', 99); self.codex('tec', 10)
        self.rodar()
        self.assertEqual((self.conta(), self.conta('codex')), ('inematds', 'tec'))
        self.assertTrue([a for a in self.avisos if 'falhou' in a])
        self.assertIn('claude', self.m.ler_estado()['conta'])
        self.m.mt.trocar_conta = certo
        self.rodar(300)
        self.assertEqual(self.conta(), 'nei')

    def test_reinicio_que_falha_mantem_a_volta_e_tenta_de_novo(self):
        certo = self.m.mt.reiniciar
        def quebra(u):
            raise SystemExit('systemd-run')
        self.m.mt.reiniciar = quebra
        self.inicio['openpcbotv3'] = self.agora - 9000
        self.claude('nei', 99, reset=7200)
        self.rodar()
        e = self.m.ler_estado()
        self.assertEqual((self.conta(), e['conta']['claude']['de'], list(e['pendentes'])), ('inematds', 'nei', ['openpcbotv3']))
        self.m.mt.reiniciar = certo
        self.rodar(300)
        self.assertEqual((self.reinicios, self.m.ler_estado()['pendentes']), ([['openpcbotv3']], {}))

    def test_bot_ocupado_na_troca_de_motor_reinicia_depois(self):
        self.claude('nei', 99); self.claude('inematds', 99)
        certo = self.m.mt.reiniciar
        self.m.mt.reiniciar = lambda u: ([], {x: '1 tarefa rodando' for x in u})
        self.inicio['inemaccbot'] = self.agora - 9000
        self.rodar()
        self.assertIn('inemaccbot', self.avisos[0])
        self.rodar(300)
        self.assertIn('inemaccbot', self.m.ler_estado()['pendentes'])
        self.m.mt.reiniciar = certo
        self.rodar(600)
        self.assertEqual((self.reinicios, self.m.ler_estado()['pendentes'], len(self.avisos)), ([['inemaccbot']], {}, 1))

    def test_troca_de_motor_interrompida_se_desfaz(self):
        arqs = {p: p.read_bytes() for _, p in self.m._arquivos() if p.exists()}
        self.claude('nei', 99); self.claude('inematds', 99)
        certo = self.m.mt.gravar_etapas
        def morre(arq, motor):
            certo(arq, motor)
            raise KeyboardInterrupt
        self.m.mt.gravar_etapas = morre
        with self.assertRaises(KeyboardInterrupt):
            self.rodar()
        self.assertTrue(self.m.ler_estado()['motor']['andamento'])
        self.m.mt.gravar_etapas = certo
        self.claude('nei', 10)
        self.rodar(300)
        self.assertEqual({p: p.read_bytes() for p in arqs}, arqs)
        self.assertNotIn('motor', self.m.ler_estado())

    def test_falta_de_credito_tem_validade(self):
        arq = self.h / '.codex-tec/sessions/2026/12/26/r.jsonl'
        arq.write_text('{"rate_limits":{"primary":null,"rate_limit_reached_type":"workspace_owner_credits_depleted"}}\n')
        os.utime(arq, (self.agora,) * 2)
        self.assertEqual(self.rodar(3600).s['codex']['tec']['pct'], 100)
        self.assertIsNone(self.rodar(7 * 3600).s['codex']['tec']['pct'])

    def test_conta_guardada_com_leitura_de_dias_nao_e_destino(self):
        self.claude('nei', 99); self.claude('inematds', 30, idade=2 * 86400)
        self.config(outro_motor=False)
        self.rodar()
        self.assertEqual(self.conta(), 'nei')

    def test_recusa_nao_volta_antes_da_hora_por_leitura_velha(self):
        self.claude('nei', 40, idade=7200)
        with sqlite3.connect(self.h / 'cota.sqlite') as db:
            db.execute('CREATE TABLE pools (pool TEXT PRIMARY KEY, blocked INTEGER DEFAULT 0, until REAL DEFAULT 0, owner TEXT, lease REAL DEFAULT 0)')
            db.execute('INSERT INTO pools(pool, until) VALUES (?, ?)', (f'claude:{self.h}/.claude', self.agora + 9000))
        self.rodar()
        self.rodar(8900)
        self.assertEqual(self.conta(), 'inematds')
        self.rodar(9100)
        self.assertEqual(self.conta(), 'nei')


    def test_queda_no_meio_da_troca_de_conta_mantem_a_volta(self):
        self.claude('nei', 99, reset=7200)
        certo = self.m.mt.trocar_conta
        def morre(plat, c):
            certo(plat, c)
            raise KeyboardInterrupt
        self.m.mt.trocar_conta = morre
        self.inicio['openpcbotv3'] = self.agora - 9000
        with self.assertRaises(KeyboardInterrupt):
            self.rodar()
        self.m.mt.trocar_conta = certo
        self.rodar(300)
        e = self.m.ler_estado()
        self.assertEqual((self.conta(), e['conta']['claude']['de'], e['manual']), ('inematds', 'nei', {}))
        self.assertEqual(self.reinicios, [['openpcbotv3']])
        self.rodar(7300)
        self.assertEqual(self.conta(), 'nei')

    def test_motor_devolvido_a_mao_com_limite_cheio_fica(self):
        self.claude('nei', 99, reset=20000); self.claude('inematds', 99, reset=20000)
        arqs = {p: p.read_bytes() for _, p in self.m._arquivos() if p.exists()}
        self.rodar()
        for p, b in arqs.items():
            p.write_bytes(b)
        self.m.mt.gravar_motor(self.m.mt.POR_ID['inemaccbot'], 'claude')
        self.rodar(300); self.rodar(600)
        self.assertEqual({p: p.read_bytes() for p in arqs}, arqs)
        self.assertEqual(len(self.avisos), 2)
        self.assertIn('à mão', self.avisos[1])

    def test_uso_acima_de_100_e_conta_cheia(self):
        self.claude('nei', 103)
        self.rodar()
        self.assertEqual(self.conta(), 'inematds')

    def test_uso_arredonda_para_baixo(self):
        self.claude('nei', 97.9)
        self.rodar()
        self.assertEqual(self.conta(), 'nei')

    def test_consulta_atualiza_a_leitura_velha_e_dispara_a_troca(self):
        self.login('nei'); self.login('inematds', -1)
        self.claude('nei', 20, idade=7200)
        self.resposta = json.dumps({'limits': [{'kind': 'weekly_all', 'percent': 99, 'resets_at': None}]}).encode()
        self.rodar()
        self.assertEqual((self.pedidos, self.conta()), (['tok-nei'], 'inematds'))
        self.assertEqual([p for p in self.h.rglob('*') if p.is_file() and p.name != '.credentials.json' and b'tok-' in p.read_bytes()], [])
        self.assertNotIn('tok-', json.dumps([self.avisos, self.m.ler_estado()]))

    def test_consulta_so_com_leitura_velha_login_valido_e_ligado(self):
        self.login('nei'); self.login('inematds', -1)
        self.claude('inematds', 30, idade=7200)
        self.rodar()                                   # nei em dia, inematds com login vencido
        self.assertIn('vencido', self.m.ler_estado()['consulta']['inematds']['motivo'])
        self.claude('nei', 20, idade=7200)
        self.config(ligado=False)
        self.rodar()
        self.config()
        self.m.Rodada(seco=True).rodar()
        self.assertEqual(self.pedidos, [])

    def test_consulta_recusada_espera_e_mantem_a_leitura(self):
        self.login('nei')
        self.claude('nei', 20, idade=7200)
        antes = self.m.arq_claude('nei').read_bytes()
        self.resposta = self.m.urllib.error.HTTPError('u', 429, 'x', {}, None)
        self.rodar(); self.rodar(1799)
        self.assertEqual(len(self.pedidos), 1)
        self.resposta = b'{"error": 1}'
        self.rodar(1801); self.rodar(3600)
        self.assertEqual(len(self.pedidos), 2)
        self.rodar(3602)
        self.assertEqual((len(self.pedidos), self.m.arq_claude('nei').read_bytes()), (3, antes))
        self.assertEqual(self.conta(), 'nei')

    def test_resposta_estranha_nao_troca_nem_apaga_a_leitura(self):
        self.login('nei', 48)
        self.claude('nei', 20, idade=7200)
        antes = self.m.arq_claude('nei').read_bytes()
        lim = lambda **k: json.dumps({'limits': [k]}).encode()
        for i, corpo in enumerate((lim(kind='novo_tipo', percent=99), lim(kind='weekly_all', percent=9900), lim(kind='weekly_all', percent=9900, resets_at='2020-01-01T00:00:00Z'),
                                   lim(kind='weekly_all', percent=99, resets_at=1e20), b'{"five_hour": {"utilization": 10}}', b'{"limits": ["x"]}', lim(kind='semana', percent=10), lim(kind='weekly_all', percent='99'), b'{"limits": 5}', b'[]', b'<html>',
                                   self.m.http.client.IncompleteRead(b'x'), OSError('rede'), RuntimeError('tok-nei'))):
            self.resposta = corpo
            self.rodar(i * 2000)
            self.assertEqual((len(self.pedidos), self.conta(), self.m.arq_claude('nei').read_bytes()), (i + 1, 'nei', antes), corpo)
            self.assertIn('nei', self.m.ler_estado()['consulta'])
            self.assertNotIn('tok-', self.m.ESTADO.read_text())

    def test_arquivo_estragado_na_conta_guardada_nao_vira_folga(self):
        self.claude('nei', 99)
        self.m.arq_claude('inematds').write_text('{"five_hour": {"utilization": 10}}')
        self.rodar()
        self.assertEqual(self.conta(), 'nei')

    def test_pedido_diario_so_na_guardada_vencida_e_uma_vez_por_dia(self):
        self.rodar()                                   # sem data de vencimento: não mexe
        self.login('inematds', 5)
        self.rodar()                                   # login em dia
        self.assertEqual(self.usos, [])
        self.login('nei', -1); self.login('inematds', -1)
        self.m.Rodada(seco=True).rodar()
        self.config(ligado=False); self.rodar(); self.config()
        self.assertEqual(self.usos, [])
        self.rodar(); self.rodar(300); self.rodar(86000)
        self.assertEqual(self.usos, ['inematds'])
        self.rodar(86401)
        self.assertEqual(self.usos, ['inematds'] * 2)
        self.assertEqual(self.avisos, [])
        self.m.mt.trocar_conta('claude', 'inematds')   # em uso: o próprio trabalho renova
        self.claude('inematds', 10); self.claude('nei', 10)
        self.rodar(200000)
        self.assertEqual(len(self.usos), 2)

    def test_pedido_diario_espera_a_rodada_sem_aviso(self):
        self.login('inematds', -1)
        self.claude('nei', 91)
        self.rodar()
        self.assertEqual((len(self.avisos), self.usos), (1, []))
        self.rodar(300)
        self.assertEqual(self.usos, ['inematds'])

    def test_pedido_diario_que_falha_avisa_e_nao_insiste(self):
        def cai(c):
            raise self.m.subprocess.TimeoutExpired('claude', 90)
        self.login('inematds', -1)
        self.uso_da = cai
        self.rodar(); self.rodar(300)
        self.assertEqual((self.usos, len(self.avisos)), (['inematds'], 1))
        self.assertIn('login', self.avisos[0])

    def test_pedido_diario_usa_a_assinatura_da_conta_certa(self):
        visto = {}
        class R:
            stdout, returncode = '{"type":"result","is_error":false,"result":"ok"}', 0
        def run(args, **k):
            visto.update(args=args, **k)
            return R
        real, self.m.subprocess.run = self.m.subprocess.run, run
        self.addCleanup(setattr, self.m.subprocess, 'run', real)
        os.environ['ANTHROPIC_API_KEY'] = 'x'
        self.addCleanup(os.environ.pop, 'ANTHROPIC_API_KEY', None)
        with (self.h / '.config/inema/modelos.env').open('a') as f:
            f.write('INEMA_CLAUDE_MENOR=claude-sonnet-5-6\n')
        self.assertEqual(self.usar_real('inematds'), 'ok')
        self.assertEqual(visto['env']['CLAUDE_CONFIG_DIR'], str(self.h / '.claude-inematds'))
        self.assertNotIn('ANTHROPIC_API_KEY', visto['env'])
        self.assertIn('claude-sonnet-5-6', visto['args'])

    def test_leitura_mais_nova_da_barra_fica(self):
        self.login('nei')
        self.claude('nei', 20, idade=7200)

        def pedir(token):
            self.claude('nei', 33, idade=-60)          # a barra grava durante a espera
            return json.dumps({'limits': [{'kind': 'weekly_all', 'percent': 99}]}).encode()
        self.m.pedir_uso = pedir
        self.rodar()
        self.assertEqual((self.conta(), self.m.ler_claude('nei', self.agora)[0][0]['pct']), ('nei', 33))
        self.assertEqual(list((self.h / 'uso').glob('.cc_limits_*')), [])

    def test_conta_com_login_encerrado_nao_e_destino(self):
        arq = self.h / '.claude-inematds/.credentials.json'
        arq.write_text(json.dumps({'claudeAiOauth': {'accessToken': 'x', 'refreshToken': 'r', 'expiresAt': 0, 'refreshTokenExpiresAt': (self.agora - 60) * 1000}}))
        self.claude('nei', 99)
        self.rodar()
        self.assertEqual(self.conta(), 'nei')
        arq.write_text('{}')
        self.rodar(300)
        self.assertEqual(self.conta(), 'nei')

    def test_login_nunca_segue_desvio(self):
        import http.server
        import threading
        vistos = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(s):
                vistos.append((s.path, s.headers.get('Authorization')))
                s.send_response(302 if s.path == '/uso' else 200)
                s.send_header('Location', '/outro')
                s.end_headers()

            def log_message(s, *a):
                pass
        srv = http.server.HTTPServer(('127.0.0.1', 0), H)
        self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        self.m.URL_USO = f'http://127.0.0.1:{srv.server_port}/uso'
        with self.assertRaises(self.m.urllib.error.HTTPError):
            self.pedir_real('tok-nei')
        self.assertEqual(vistos, [('/uso', 'Bearer tok-nei')])


if __name__ == '__main__':
    unittest.main()
