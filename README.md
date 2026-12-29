# EngineBridge

[![EngineBridge](guia/assets/banner.jpg)](https://inematds.github.io/enginebridge/guia/)

**[Português](README.md) · [English](README.en.md) · [Español](README.es.md)**

## O que é

Sua automação pode parar quando uma assinatura atinge a cota, mesmo tendo outra disponível. O EngineBridge é uma ferramenta local para escolher qual motor de IA atende cada etapa e usar uma alternativa declarada quando isso for permitido. Serve para quem mantém bots, scripts e rotinas com Claude Code e Codex. Você define perfis, modelos e esforço; o programa resolve a escolha sem consultar uma IA. Para executar textos, precisa de Python e dos programas autenticados pela assinatura.

**Versão 1.10.10 — núcleo local funcional; integração com os sistemas reais ainda pendente.**

[Guia completo](https://inematds.github.io/enginebridge/guia/) · [Arquitetura](docs/ARQUITETURA.md) · [Plano de adoção](docs/ADOCAO.md) · [Referências e revisão Astra](docs/REFERENCIAS.md)

## Instalar e verificar

```bash
git clone https://github.com/inematds/enginebridge.git
cd enginebridge
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
python3 -m enginebridge resolve --project demonstracao --stage roteiro
```

Requer Python 3.11+ e PyYAML 6. Os perfis de demonstração usam modelos explícitos e podem ser resolvidos sem login. Os níveis herdados usam `~/.config/inema/modelos.env`; em outra máquina, configure `modelos_env` e os caminhos dos executáveis no YAML. A resolução não verifica a existência do modelo na assinatura.

## Simular a troca sem consumir modelos

```bash
printf 'Crie um roteiro curto.' | python3 -m enginebridge --state .state/demo.sqlite run --project demonstracao --stage roteiro --simulate --fail-first
python3 -m enginebridge --state .state/demo.sqlite status
```

A simulação produz uma rejeição de cota no Codex, registra uma suspensão temporária no SQLite e entrega o mesmo pedido ao executor fictício Claude. O campo `simulado` diferencia essa saída de uma execução real. Não altera serviços, não consulta saldo e não chama modelos.

## Quanto custa

O guia e o kit são gratuitos. Para gerar textos, você precisa ter assinatura do Claude Code ou do Codex; para trocar de um para o outro, precisa das duas. O kit não usa chave de API nem cobra por uso. Confira o preço no site oficial de cada uma.

- **🧠 IA:** Claude Code ou Codex responde ao texto que você envia com o comando run. Cada pedido real gasta o limite da assinatura escolhida.
- **⚙️ Programa, sem IA:** Escolher o motor, simular a troca, ver o estado e bloquear uma conta. Tudo roda em Python no seu computador, sem chamar IA.
- **🔌 Serviço externo:** Nenhuma API de modelo é usada. A consulta opcional de uso do Claude acessa a internet, mas só lê a cota e não chama modelo.

## O que vem no kit

Este kit serve para definir qual IA atende cada etapa da sua automação e usar a alternativa que você declarou quando a cota de uma assinatura acaba. Para isso, você recebe:

**As peças principais**

- **[Seletor de motor](enginebridge/core.py)**: mostra qual IA, modelo e esforço cada etapa vai usar, sem chamar nenhuma IA nem conferir o saldo.
- **[Executor de textos](enginebridge/adapters.py)**: envia o pedido ao Claude Code ou ao Codex pela assinatura e devolve só texto, com as ferramentas da IA desligadas.
- **[Controle de cota por conta](enginebridge/state.py)**: guarda quais contas estão suspensas e deixa passar um trabalho por vez em cada uma.
- **[Comandos do terminal](enginebridge/cli.py)**: simula uma falta de cota, muda o motor preferido e suspende ou libera uma conta.
- **[Ficha de regras](config/enginebridge.yaml)**: reúne motores, perfis, projetos, etapas e alternativas num arquivo que você edita.
- **[Modelo de níveis](config/modelos.example.env)**: traz um exemplo com o modelo e o esforço do nível executor para o Claude e o Codex.

**O que vem junto**

- **[Troca de conta do Claude](scripts/claude-conta)**: alterna entre duas contas e mostra login, uso e sessões abertas; os nomes são fixos e pedem adaptação, no Linux.
- **[Painel de troca por serviço](scripts/motor-troca)**: mostra e troca motor e conta de cada serviço; a lista é a dos sistemas do INEMA e serve de modelo para adaptar.
- **[Vigia de limites](scripts/chaveamento)**: a cada 5 minutos confere quanto cada conta já usou, avisa aos 90% e passa os trabalhos novos para outra conta aos 98%; os números e o liga/desliga ficam num arquivo.
- **[Exemplos de uso](examples/)**: mostram como um programa em Python e um script de terminal consultam a escolha, sem chamar IA.
- **[Testes automáticos](tests/test_bridge.py)**: conferem escolha, troca por cota, bloqueios e erros com programas fictícios, sem gastar assinatura.
- **[Documentos de apoio](docs/)**: explicam a arquitetura, o plano para adotar aos poucos e as ideias futuras, ainda não prontas.

## Preparar contas em uma máquina nova

Instale Claude Code e Codex, autentique pela assinatura no terminal e ajuste `binario` no YAML. Nunca use uma chave de API. O campo opcional `conta_env` aponta para um arquivo de dados com a pasta da conta: `CODEX_HOME=/caminho` no Codex e `CLAUDE_CONFIG_DIR=/caminho` no Claude. Sem a variável, vale a pasta padrão de cada programa. A cota segue a conta: cada pasta ganha seu próprio pool (`claude:~/.claude-inematds`), e bloquear o pool base suspende todas as contas daquele motor.

```bash
codex login
claude auth login
mkdir -p ~/.config/inema
test -f ~/.config/inema/modelos.env || cp config/modelos.example.env ~/.config/inema/modelos.env
```

O exemplo de modelos só é copiado se não existir configuração central. A etapa `demonstracao/padrao` herda o motor global e permite observar a troca com `prefer`; roteiro e crítica continuam com perfis fixados.

## Duas contas do Claude: ter, manter e trocar

Cada assinatura do Claude Code fica numa pasta própria de login: a primeira na pasta padrão `~/.claude`, a segunda em `~/.claude-inematds`. As duas ficam logadas ao mesmo tempo e não se misturam. O `claude-conta` escolhe qual vale por padrão; no Codex, o mesmo papel é do `codex-conta`.

1. 🧠 Criar a pasta da segunda conta, com links para regras, ganchos, skills, agentes, plugins e memória: `claude-conta preparar inematds`.
2. 🧠 Logar pela assinatura nessa pasta, uma vez: `CLAUDE_CONFIG_DIR=~/.claude-inematds claude auth login --claudeai --email <e-mail>`. Se o navegador não abrir, copie o link impresso, autorize com a conta certa e cole o código no próprio terminal.
3. ⚙️ Conferir os logins e o uso de cada conta: `claude-conta` e `claude-conta uso`.
4. 🧠 Trocar o padrão: `claude-conta inematds` (ou `claude-conta nei` para voltar). Vale para terminais novos, timers, serviços que iniciarem depois e o EngineBridge; `--reinicia` também reinicia os serviços sempre ligados.
5. 🧠 Usar a outra conta numa sessão só, sem mudar o padrão: `CLAUDE_CONFIG_DIR=~/.claude-inematds claude`.
6. ⚙️ O EngineBridge lê a escolha pelo `conta_env` do motor claude, dá a cada conta seu próprio pool de cota (`claude:~/.claude-inematds`) e recusa trabalho resolvido na conta anterior ("Conta alterada").
7. 🧠 Ver e trocar motor e conta de cada serviço: `scripts/motor-troca status`, `motor-troca motor <exb|v3|inemaccbot|aventuras|continua|todos> <claude|codex>`; uma etapa só: `motor-troca etapa ag:<sistema> <etapa> <claude|codex> <SUPER|TOPO|EXECUTOR|MENOR> <esforço|nivel>`, `motor-troca conta <claude|codex> <conta>` ou `motor-troca tudo <claude|codex> <conta>`. Os mesmos botões ficam no card EngineBridge do painel Jarvis (v3). Troca de conta reinicia os bots sempre ligados em 3 s; serviço ocupado fica de fora e é avisado.

A barra de status mostra `cc:` e `cx:` com a conta do Claude e do Codex de cada sessão. Sessões e serviços já abertos continuam na conta antiga até reiniciar. A conta da pasta padrão é usada sem a variável `CLAUDE_CONFIG_DIR`: com ela, o Claude leria outro arquivo de estado e perderia conectores. Conectores com login próprio (MCP) pedem login de novo na pasta nova.

### Trocar de conta antes de o limite acabar

1. ⚙️ O timer `exb-chaveamento` roda `scripts/chaveamento` a cada 5 minutos. Ele consulta na internet o uso das contas do Claude, com o login da assinatura (sem chave de API, sem modelo, sem gastar cota), e lê nesta máquina as sessões do Codex e a trava de cota. Funciona com todos os terminais fechados.
2. 🧠 Números e botões: Central, menu **Limites de uso** (grava `~/.config/inema/chaveamento.json`). Sem o arquivo, fica desligado.
3. ⚙️ Aos 90%, aviso no v3 e, com a opção "segurar" ligada, o `continua` não abre sessões longas novas até o uso baixar ou a conta trocar. Aos 98%, os trabalhos novos vão para outra conta do mesmo motor; se nenhuma tiver folga, para o outro motor. Quando o limite renova, volta sozinho.
4. 🧠 Conta escolhida à mão vale: ele não desfaz a sua escolha.
5. ⚙️ Uma vez por dia, ele faz um pedido mínimo na conta guardada (`inematds`), pela assinatura, para o Claude renovar o login dela. Isso gasta um pouco da cota dessa conta e não gera cobrança.

**Por que o pedido diário existe:** o login do Claude vale cerca de 8 horas e só o próprio Claude renova, quando a conta é usada. Sem login válido, não dá para consultar o uso; com a leitura velha de mais de 24 horas, a conta deixa de servir de reserva e, no limite, os trabalhos iriam para o Codex.

| O que ele faz | Usa internet | Gasta cota | Gera cobrança |
|---|---|---|---|
| Consultar o uso do Claude, a cada 5 minutos | sim | não | não |
| Ler as sessões do Codex e a trava de cota, a cada 5 minutos | não | não | não |
| Pedido mínimo na conta guardada, 1 vez por dia | sim | um pouco | não |

O pedido diário só acontece com a troca ligada, a conta guardada e o login vencido. Ele roda sem ferramentas nem ganchos, com o modelo `INEMA_CLAUDE_MENOR` do `modelos.env`. Se falhar, avisa no v3 e tenta de novo no dia seguinte; recusa por limite cheio só fica registrada. As contas liberadas ficam em `USO_DIARIO`, no `scripts/chaveamento`. Para parar tudo, desligue a troca na Central.

```bash
scripts/chaveamento --seco     # mostra o uso de cada conta e o que faria, sem mudar nada
scripts/chaveamento --ver      # última situação gravada
cp scripts/exb-chaveamento.{service,timer} ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now exb-chaveamento.timer
```

### Login da segunda conta, uma vez só

O login é feito por você, no seu terminal, porque é a autorização da assinatura. Testado em 20/11/2026 numa máquina em que o navegador não abre sozinho:

1. Num terminal fora do Claude, com a janela larga para o link não quebrar, rode `CLAUDE_CONFIG_DIR=~/.claude-inematds claude auth login --claudeai --email <e-mail-da-conta>`.
2. O comando imprime um link `https://claude.ai/oauth/authorize?...` e fica esperando. Não feche nem aperte Enter.
3. Copie o link inteiro e abra em qualquer navegador. Use janela privada ou o celular se o navegador já estiver logado na outra conta, e confira que a página mostra a conta certa antes de clicar em Authorize.
4. A página mostra um código. Cole o código inteiro, inclusive a parte depois do `#`, no mesmo terminal que está esperando, e dê Enter. Colar no chat do Claude não funciona: o código só vale para aquele comando, uma vez, e expira em poucos minutos.
5. Confira com `claude-conta`: a pasta nova deve mostrar o e-mail da segunda conta. Se aparecer "(sem login)", repita a partir do passo 1 e use o código novo.

### Trocar de conta com sessões abertas (cota acabou no meio)

Uma sessão aberta não troca de conta sozinha. Feche e reabra cada uma na conta nova; a conversa continua, porque as duas contas usam a mesma pasta de conversas (`~/.claude-inematds/projects` é link para `~/.claude/projects`). Testado em 21/11/2026, com a inematds no limite de 5 h:

1. 🧠 Escolher a conta: `claude-conta nei` (ou `claude-conta inematds`). Conferir a folga antes com `claude-conta uso`.
2. ⚙️ Ver quais sessões estão abertas, em qual terminal e conta, e quais foram fechadas: `claude-conta sessoes` (ou `claude-conta sessoes ~/projetos/<pasta>`). Mostra o id e o último pedido de cada uma; `← esta` marca a sessão de onde o comando foi chamado.
3. 🧠 Em cada terminal: sair com `/exit` e, na mesma pasta, rodar `unset CLAUDE_CONFIG_DIR CLAUDE_CONTA_AUTO` (só se o terminal estava na outra conta) e `claude --resume <id>`.
4. 🧠 Conferir na barra de status: `cc:nei` (ou `cc:inematds`).

Não use `claude --continue` quando houver mais de uma sessão na mesma pasta: ele abre a conversa mais recente da pasta, que pode ser outra. Com o id, o `--resume` abre a certa; sem o id, mostra a lista para escolher.

### Qual conta o vigia usa quando continua um trabalho

O vigia `continua` (`~/projetos/wifi/continua`) retoma um trabalho registrado com `CONTINUAR.md` abrindo uma sessão nova do Claude pela assinatura. Ele usa a conta escolhida no `claude-conta` **na hora em que abre essa sessão**, e não a conta da sessão que registrou o trabalho: o registro não guarda a conta. Conferido no código em 17/12/2026.

1. ⚙️ O vigia é um timer do systemd: cada rodada é um processo novo e lê o ambiente do systemd daquele momento. É ali que o `claude-conta` grava `CLAUDE_CONFIG_DIR` (conta inematds) ou apaga a variável (conta nei, pasta padrão `~/.claude`).
2. ⚙️ A sessão nova sobe por `systemd-run --user`, que também lê o ambiente do systemd, e não o do terminal onde você trabalhava.
3. ⚙️ O executor (`ia_motor.py`) remove chaves de API do ambiente, mas mantém `CLAUDE_CONFIG_DIR`; o controle de cota segue a mesma pasta de conta.

Exemplo: você trabalhava na inematds, registrou o trabalho e depois rodou `claude-conta nei`. Quando o vigia chamar, a continuação roda na **nei**.

- Uma retomada que já começou termina na conta em que começou.
- O terminal onde você trabalhava segue na conta antiga até fechar.
- O vigia não precisa de `--reinicia`: a próxima rodada já pega a troca.
- Conta sem cota: trocar a escolha faz as próximas retomadas usarem a outra conta. Um trabalho pausado por cota reabre na conta escolhida quando voltar.

```bash
claude-conta                                        # conta escolhida e o que o systemd vê agora
claude-conta nei                                    # próximas retomadas na nei
claude-conta inematds                               # próximas retomadas na inematds
python3 ~/projetos/wifi/continua/continua.py --status
```

**Pendente:** o cron e outros chamadores diretos do `claude` ainda não seguem a escolha. Próximo passo: todos lerem a conta ativa, e depois o EngineBridge passar a ter conta ativa e contas secundárias, usando a secundária quando a ativa bater na cota.

## Preferência global e exceções

```bash
python3 -m enginebridge prefer claude
python3 -m enginebridge resolve --project demonstracao --stage padrao
python3 -m enginebridge prefer codex
python3 -m enginebridge resolve --project demonstracao --stage padrao
```

`prefer` modifica apenas este YAML e preserva comentários. Etapas com `perfil` ou `motor` explícito permanecem fixadas; a troca global afeta as etapas sem essa escolha. Modelo e esforço herdados continuam na fonte central existente. Esforço não mede equivalência de qualidade entre famílias de modelos.

```bash
python3 -m enginebridge --state .state/demo.sqlite block --pool codex-principal
python3 -m enginebridge --state .state/demo.sqlite unblock --pool codex-principal
```

Suspender uma conta impede novas admissões no EngineBridge, inclusive em trabalhos já resolvidos. Retirar o bloqueio manual preserva eventual suspensão temporária por cota. O estado padrão fica em `~/.local/state/enginebridge/state.sqlite`; todos os consumidores da mesma máquina devem compartilhar esse caminho e a configuração. Não coloque esse SQLite em rede.

## Executar um texto pela assinatura

```bash
printf 'Responda com uma frase sobre perfis por etapa.' | python3 -m enginebridge run --project demonstracao --stage roteiro
```

Este comando consome a assinatura escolhida. Usa Claude Code ou Codex em diretório temporário, sem MCP pessoal, sem shell habilitado e sem sessão nativa compartilhada. As credenciais de API são removidas do ambiente. Não executa workflows de agente, publicação, imagens ou tradução. Os binários precisam aceitar os argumentos documentados pelo adaptador; os testes locais usam executáveis fictícios, sem comprovar login ou funcionamento real de ambos os CLIs.

## Contrato de continuidade

- Seleção por chamada, etapa, projeto e preferência global, sempre sujeita às permissões e às etapas fixadas.
- Alternativa explícita em etapas fixadas; em etapas livres, alternativas do projeto ou globais.
- Cota compartilhada por conta (`quota_pool`), independente do nome do modelo; uma execução simultânea por pool neste núcleo.
- Rejeição estruturada de cota, sem resposta parcial nem ferramentas, permite tentar a alternativa e persistir a suspensão temporária.
- Erro local, timeout, mensagem de erro apenas em prosa ou resultado recusado pelo validador interrompem o trabalho, sem repetição automática.
- Cada trabalho guarda uma cópia resolvida dos modelos; bloqueios urgentes e mudança da conta são conferidos antes de cada tentativa.

Há exemplos de consumo Python e CLI em `examples/`. Não há integração ativada com OpenPCBotV3, Refazvideo ou crons. OpenRouter aparece desabilitado como extensão futura; não existe adaptador de API nesta versão, mesmo que alguém altere `habilitado` no YAML.

## Desenvolvimento

```bash
python3 -m compileall -q enginebridge examples tests
python3 -m unittest discover -s tests -v
python3 -m enginebridge --version
```

[Licença MIT](LICENSE). O desenho reaproveita as referências de provedores independentes do WiFi e a crítica do Astra, preservadas em `docs/`.
