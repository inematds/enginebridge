| data | o que quebrou | menor correção | prompt ou infra |
|---|---|---|---|
| 2026-12-29 | executor de texto deixava o Codex criar subagentes, e ferramenta do tipo `tool_call` passava sem ser notada | desligar a lista inteira de ferramentas e aceitar só mensagem, raciocínio e erro | infra |
| 2026-12-24 | recusa de cota real do Codex (`turn.failed` só com `message`, sem `code`) virava `erro-incerto`: sem reserva, sem trava, sem motivo; o zelador perdeu 2 consertos prontos | reconhecer as duas mensagens reais no evento de falha (apóstrofo curvo ou reto) e levar o motivo ao erro | infra |
| 2026-12-02 | `build-guide.py` regrava README.en/es a partir do i18n e apagaria a seção "contas com sessões abertas" (v1.2.1), que só existia nos READMEs | não rodar o build sem antes levar ao i18n o que está só no README; aqui o README foi restaurado e editado à mão | prompt |
| 2026-12-02 | Testes quebraram depois do `prefer claude` (liam o motor_preferido ao vivo do yaml) | setUp fixa motor_preferido codex | infra |
| 2026-11-21 | `claude-conta nei` não valia num terminal que herdou `CLAUDE_CONFIG_DIR` da inematds do systemd (sem a marca CLAUDE_CONTA_AUTO, contava como escolha manual) | systemd recebe também `CLAUDE_CONTA_AUTO` junto com a pasta | infra |
| 2026-11-20 | terminal aberto antes do `claude-conta inematds` abriu o Claude na nei (a escolha era lida só ao abrir o terminal) | `claude-conta.sh` relido na hora de abrir o Claude, pela função `claude()` e pelo `cc.sh`; escolha manual de `CLAUDE_CONFIG_DIR` vence | infra |
| 2026-11-17 | parser de cota do Claude esperava error.type; a recusa real usa api_error no topo e traz texto em result, então nunca seria reconhecida | aceitar o formato real (is_error + terminal_reason api_error + api_error) com teste da recusa de 16/11 | prompt |
| 2026-11-16 | guia resolvia nível herdado antes de preparar configuração central em máquina nova | mover preparação da conta/modelos antes do exemplo global | prompt |
| 2026-11-16 | busca de ID ignorou objetos JSON e escolheria identificador existente no portal | considerar id com e sem aspas antes de inserir | prompt |
| 2026-11-16 | regeneração do PRO com fontes de conteúdo antigas no worktree retiraria 30 itens | usar snapshot completo das fontes atuais e comparar IDs antes de publicar | infra |
| 2026-11-16 | helper de catálogo não reconheceu declaração TypeScript com tipo | aceitar anotação antes do sinal de igual na busca | prompt |
