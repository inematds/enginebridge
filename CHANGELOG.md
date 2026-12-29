# Changelog

## v1.11.11 — 2026-12-29

- **Memória (hindsight) e bot v2 (openpcbot) entram na troca de conta.** Reiniciam quando ela muda, só sem chamada de IA em andamento; ocupados, o vigia tenta de novo a cada 5 minutos. Vale também para `claude-conta --reinicia`.

## v1.10.11 — 2026-12-29

- `motor-troca status`: as dúvidas da Rede INEMA no Telegram também seguem o motor do exb.

## v1.10.10 — 2026-12-29

- **Executor de texto no Codex sem nenhuma ferramenta de agente.** Faltava desligar a criação de subagentes (terminal, arquivos e internet já estavam desligados). Provado com um modelo falso local no codex-cli 0.180.0.
- Resposta do Codex com qualquer item de ferramenta, conhecido ou novo, é descartada; antes só quatro tipos eram reconhecidos.

## v1.10.9 — 2026-12-29

- **A troca automática pergunta quem confere** (Nei: "se a troca é feita, pedir para selecionar quem vai atender as cruzadas"). Motor sem cota em todas as contas: o aviso diz quais peças deixam de ter conferência cruzada. Conta cheia: diz se o crítico, o revisor ou a conferência de um projeto ficou nela. A escolha é feita na Central, que grava; o vigia só lê o `modelos.env`. Sem resposta, as peças seguem.
- Na volta, se o crítico ou o revisor foi mudado durante a troca, o aviso diz como era antes. Sem resposta, vale a escolha feita.
- Troca de conta interrompida no meio não perde mais o caminho de volta da troca anterior, e um `ia.yaml` fora do formato não impede a troca dos outros projetos.
- `motor-troca status`: o juiz da Rede INEMA aparece seguindo o motor do exb; as dúvidas do Telegram continuam fixas no Claude.

## v1.9.9 — 2026-12-29

- **Bot ocupado numa troca de conta feita à mão não fica mais para trás.** O vigia tenta de novo a cada 5 minutos, como já fazia na troca automática (com a troca automática ligada em Limites de uso).
- `motor-troca status` diz, por etapa, a conta escrita no arquivo para cada motor (`contas_fixas`: `claude_dir` e `codex_home`) e as contas sem o conector que ela usa (`contas_sem`). A Central usa isso na tela Chavear o exb.
- O aviso de conector ausente olha a conta em que a etapa roda de verdade e vale também para etapa com `mcp_servidor` sem `capacidade: mcp` (gitbombando).

## v1.8.9 — 2026-12-26

- **A conta guardada não some mais da troca** (Nei: "pode usar a inematds uma vez por dia"). Uma vez por dia, com o login vencido, o vigia faz um pedido mínimo na `inematds` pela assinatura, e o Claude renova o login dela. Gasta um pouco da cota dessa conta, sem cobrança. Falha avisa no v3.
- README nos três idiomas explica a troca de conta, o que usa internet, o que gasta cota e por que o pedido diário existe.

## v1.8.8 — 2026-12-26

- **O vigia de limites enxerga o uso do Claude com os terminais fechados** (Nei: "vc não tem outra maneira de consultar, então faça isso"). A cada 5 minutos, consulta a porcentagem com o login da assinatura, como a barra de status já fazia. Sem chave de API, sem modelo e sem gasto de cota.
- Consulta só com a troca ligada, leitura com mais de 4 minutos e login válido. Se o serviço recusar, espera 30 minutos. Login vencido não é renovado pelo vigia: vale a última leitura.

## v1.8.7 — 2026-12-26

- **Troca de conta antes de o limite acabar** (Nei: "pode ativar o 90-98, mas veja nos painéis um lugar para eu mexer nesses números e ligar ou desligar"). `scripts/chaveamento`, a cada 5 minutos: aos 90% avisa, aos 98% passa os trabalhos novos para outra conta e, se nenhuma tiver folga, para o outro motor, com cópia exata para voltar igual. Volta sozinho quando o limite renova. Números e botões na Central, menu Limites de uso.
- Só usa leitura local. Leitura velha nunca prova folga; limite de um modelo só (Fable) não dispara troca; conta escolhida à mão não é desfeita; queda no meio da troca é desfeita ou concluída na rodada seguinte.
- `continua` pode segurar as sessões novas a partir dos 90% (opção, começa desligada).

## v1.7.7 — 2026-12-26

- **Reconhece a falta de cota do Codex como ela chega de verdade.** A recusa real do `codex exec --json` traz só o texto ("You've hit your usage limit", "Your workspace is out of credits"), sem código. Antes virava "resultado incerto", sem passar para a alternativa. Agora suspende a conta e segue a alternativa declarada. O texto é lido só no evento de falha, nunca na resposta do modelo.
- O motivo do erro do Codex aparece na mensagem, também quando todas as rotas estão esgotadas.
- **`zelador/revisar` sem alternativa.** Conserto feito pelo Claude só entra sozinho com aprovação do Codex; sem cota, o zelador guarda e tenta depois (precisa do zelador 1.11.3 ou mais novo).

## v1.7.6 — 2026-12-24

- **`motor-troca` conhece mais dois sistemas: `imobviral` e `yt-pubx`** (título, descrição e capa dos vídeos). Os dois usavam o Codex e ficavam fora da lista, então uma troca geral não chegava neles.

## v1.7.5 — 2026-12-24

- **Um nome só por conta na tabela de cota.** O núcleo passa a usar as mesmas chaves do openpcbotv3 e do `ia_motor.py` (`claude:<pasta>`, `codex:<pasta>`). A recusa anotada por um vale para todos.
- `enginebridge block --pool claude` (ou o `quota_pool` do motor) suspende todas as contas conhecidas daquele motor, também para o v3 e os robôs. O nome antigo (`claude-principal:claude-inematds`) continua aceito. Conta usada pela primeira vez depois do bloqueio só é segurada pelo núcleo: repetir o comando.
- Novo `docs/ANALISE-V3-FILA-EXB-2026-12-24.md`: o que melhorar na ligação entre v3, inemaccbot e exb.

## v1.6.5 — 2026-12-24

- `motor-troca status`: a tradução no Codex mostra a conta do Codex em uso (antes mostrava sempre a conta do Claude).

## v1.6.4 — 2026-12-22

Ajuste de **uma etapa só**: `motor-troca etapa ag:<sistema> <etapa> <motor> <nível> <esforço|nivel>` muda só a etapa pedida, relê o arquivo e desfaz se algo mais mudou. O Zelador entra na lista de agendados (nível e esforço; o motor segue o exb). `enginebridge.yaml`: a etapa aceita `esforco: low|medium|high`, que vence o esforço do nível. O painel do v3 usa isso no bloco "Por sistema e etapa".

## v1.5.4 — 2026-12-22

Opus 5.5 → Opus 5.6 no perfil `claude-alternativo`, no `modelos.example.env` e no exemplo do guia (PT/EN/ES). Os níveis (topo, executor, menor) continuam vindo do `modelos.env` central. `motor-troca`: o motivo da tradução fixa deixa de citar um modelo e aponta para `INEMA_TRADUCAO_*`.

## v1.5.3 — 2026-12-18

Nova etapa `zelador/revisar` (Codex no nível topo do modelos.env, Claude como alternativa, 600 s): revisor independente da fase 3 do zelador, que aprova ou barra o conserto feito por um agente Claude.

## v1.5.2 — 2026-12-18

Cada etapa pode ter `timeout` próprio (1–1800 s), que vence o `global.timeout`. Nova etapa `zelador/grandeza` (nível topo, 900 s): a análise semanal de ordem de grandeza do zelador.

## v1.4.2 — 2026-12-17

Nova seção "Qual conta o vigia usa quando continua um trabalho" no guia e nos READMEs (PT/EN/ES): o `continua` usa a conta escolhida no `claude-conta` na hora em que abre a sessão nova (ambiente do systemd), não a conta de quem registrou. O `readme` de `i18n/en.json` e `i18n/es.json` voltou a acompanhar os READMEs (estava sem a parte de sessões abertas).

## v1.4.1 — 2026-12-02

`motor-troca` cobre os **agendados** (cron e timers): 21 sistemas com `ia.yaml` mais 2 fixos no código, com plataforma, modelo e esforço resolvidos por etapa. `motor ag:<id>|agendados <claude|codex>` troca só etapas por assinatura de texto, agente e visão (imagem, API e MCP ficam fixos); modelo fixo do outro motor vira nível (luna/sonnet → MENOR, outro → EXECUTOR). Alerta quando a etapa MCP está numa conta sem login no conector. Testado contra cópias com o validador de cada projeto (ida e volta). O `continua` passou de serviço para agendado.

## v1.3.1 — 2026-12-02

Novo `scripts/motor-troca`: mostra e troca o motor (Claude/Codex) de cada serviço (exb, v3, inemaccbot, Aventuras, continua) e a conta de cada plataforma, ou tudo de uma vez. Lista fechada, YAML editado por linha (mantém comentários), conta em uso lida do ambiente de cada processo, reinício destacado só do que precisa e serviço ocupado fica de fora. Usado pelo card EngineBridge do painel Jarvis (v3 3.48.25). Motor preferido passou a `claude`.

## v1.1.0 — 2026-11-20

Seção "Duas contas do Claude" no README e no guia (PT/EN/ES), com o login passo a passo. Conta do Claude escolhível como a do Codex: `conta_env` com `CLAUDE_CONFIG_DIR`, conferência "Conta alterada" também no Claude, a variável do ambiente nunca vence a rota, pool de cota por conta (bloquear o pool base suspende todas). Novo `scripts/claude-conta` (preparar, trocar, uso). 3 testes novos.

## v1.0.0 — 2026-11-16

Primeiro núcleo local de política, perfis, assinaturas, estado SQLite e testes simulados. Integrações de produção não ativadas.
