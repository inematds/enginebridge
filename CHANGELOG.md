# Changelog

## v1.3.1 — 2026-12-02

Novo `scripts/motor-troca`: mostra e troca o motor (Claude/Codex) de cada serviço (exb, v3, inemaccbot, Aventuras, continua) e a conta de cada plataforma, ou tudo de uma vez. Lista fechada, YAML editado por linha (mantém comentários), conta em uso lida do ambiente de cada processo, reinício destacado só do que precisa e serviço ocupado fica de fora. Usado pelo card EngineBridge do painel Jarvis (v3 3.48.25). Motor preferido passou a `claude`.

## v1.1.0 — 2026-11-20

Seção "Duas contas do Claude" no README e no guia (PT/EN/ES), com o login passo a passo. Conta do Claude escolhível como a do Codex: `conta_env` com `CLAUDE_CONFIG_DIR`, conferência "Conta alterada" também no Claude, a variável do ambiente nunca vence a rota, pool de cota por conta (bloquear o pool base suspende todas). Novo `scripts/claude-conta` (preparar, trocar, uso). 3 testes novos.

## v1.0.0 — 2026-11-16

Primeiro núcleo local de política, perfis, assinaturas, estado SQLite e testes simulados. Integrações de produção não ativadas.
