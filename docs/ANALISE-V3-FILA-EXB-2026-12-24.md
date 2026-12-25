# v3 + fila do inemaccbot + exb: o que pode melhorar (24/12/2026)

**Como li o pedido:** analisar o bot v3 (`openpcbotv3`), a fila que ele herdou do `inemaccbot`, a passagem de trabalho entre os dois e o papel do exb (`enginebridge`) nisso.

**Situação em 24/12, à noite:** propostas A, B e C aplicadas depois do "pode" do Nei (v3 3.52.48 e exb 1.7.5). As outras esperam decisão. O texto abaixo descreve como estava antes.

| Proposta | O que ficou |
|---|---|
| A | Com reserva configurada, ela assume. Sem reserva, o v3 avisa uma vez e guarda o pedido até a cota voltar; só pergunta curta, situação e resposta solta não ficam guardadas (3.53.49) |
| B | Um nome por conta; suspender pelo exb segura o v3 e os robôs. O resumo de conversas do v3 entrou na trava, e o inemaccbot também: sem cota, o trabalho dele espera (0.40.17) |
| C | O motivo do Codex vem da saída certa. A recusa de cota grava a trava por 1 hora; falta conferir com uma recusa real |

**Fontes:** código dos três projetos, bancos do v3 e do inemaccbot (só leitura), tabela de cota do exb, `FALHAS.md` dos três e as análises de 18/12 e 22/12. "30 dias" vai de 24/11 a 24/12.

---

## Resposta curta

1. **O maior defeito é pedido sem cota que morre em vez de esperar.** Foram 19 das 28 falhas de agente do v3 em 30 dias. A fila já sabe adiar um trabalho, mas o v3 não usa isso no agente.
2. **A cota tem um banco só, mas dois jeitos de escrever o nome da conta.** Por isso, suspender uma conta pelo exb não segura o v3 nem os robôs agendados. O Codex não tem trava nenhuma no v3.
3. **Um pedido longo segura todos os outros.** O v3 roda um agente por vez. Em 14/12, um job travado por 3 horas prendeu 7 mensagens, entre elas os arquivos que ele mesmo precisava.
4. **A fila do inemaccbot não está integrada, está copiada.** São dois códigos que já se afastaram, e cada um tem proteções que faltam no outro.
5. **O inemaccbot quase não recebe trabalho:** 6.626 jobs em agosto, 9 em dezembro. Antes de investir nele, você precisa decidir para que ele serve.
6. **A base é boa.** As três suítes passam (v3 483 testes, inemaccbot 1.201, exb 26) e os dois serviços estão de pé. O que falta é ligação entre as peças, não um sistema novo.

**Se for fazer só três coisas:** propostas A, B e C, nessa ordem.

---

## 1. Como funciona hoje

```mermaid
flowchart LR
  N[Você: Telegram ou painel] --> V3[v3: roteador]
  V3 -->|resposta curta| OL[Ollama local]
  V3 -->|fila agente, 1 por vez| AG[Claude ou Codex]
  AG -->|trabalho demorado| CO[continua]
  AG -.->|script avulso, 20/11| IC[inemaccbot: fila com fases]
  IC -.->|aviso, sem caminho de volta| V3
  EX[(cota: banco do exb)] --- AG
  EX --- RB[robôs agendados: ia_motor.py]
  EN[núcleo do exb] ---|outro nome de conta| EX
```

O exb é três coisas diferentes, com usos bem diferentes:

| Parte do exb | Quem usa | Situação |
|---|---|---|
| Troca de motor, conta e nível (`motor-troca` e o card do painel) | Você, no painel | É a parte útil no dia a dia |
| Banco de cota (`state.sqlite`, tabela `pools`) | v3 e robôs agendados | Em uso, com o problema da proposta B |
| Núcleo que escolhe o motor (`resolve` e `run`) | Só o zelador | O v3 e o inemaccbot não passam por ele |

A frase "o exb não tem consumidor real", da auditoria de 18/12, vale só para o núcleo, e hoje nem para ele por inteiro.

---

## 2. Números

**Agente do v3, 30 dias: 185 trabalhos, 28 falhas (15%).**

| Causa | Falhas | Observação |
|---|---|---|
| Claude sem cota | 19 | 16 recusados na hora; 3 pararam no meio, com 75 min de trabalho interrompido |
| Codex saiu com erro | 8 | Todas em 01/12, em duas horas. A mensagem gravada não mostra a causa (proposta C) |
| Passou do limite de 3 h | 1 | Job #207082 |

Duas das 19 (21 e 22/12) foram trava falsa, já corrigida em 22/12 (v3 3.51.43).

**Espera na fila do agente:** metade começa em 1 segundo e 90% em até 4 minutos. Só 10 de 186 esperaram mais de 30 minutos, todos em dois dias (14 e 16/12). É raro, mas quando acontece para tudo.

**Trabalhos por mês no inemaccbot:** agosto 6.626 · setembro 2.117 · outubro 239 · novembro 32 · dezembro 9.

---

## 3. Propostas

### A. Pedido sem cota espera a cota voltar

- **Medida:** 19 falhas em 30 dias. Em 16/12, quatro pedidos tiveram de ser recolocados na fila a seu pedido, às 17:00, com a cota de volta desde as 16:40.
- **Causa:** o agente entra na fila com uma tentativa só. A recusa por cota é tratada como falha comum, mesmo trazendo o horário de volta. O adiamento já existe na fila (`reagendar`) e é usado em outras tarefas.
- **Mudança:**
  1. Pedido de produção (vídeo, guia, projeto) recusado por cota volta à fila com a hora de retorno, sem contar como falha.
  2. Pergunta curta não espera: responde na hora que está sem cota. Uma pergunta de situação respondida 4 horas depois não serve.
  3. Um aviso só, com a hora prevista. Se a volta passar de 12 horas, o aviso pergunta: esperar, trocar de conta ou cancelar.
  4. Reserva declarada em variável (`INEMA_AGENTE_RESERVA`), igual já existe para imagem, transcrição e crítico. Vazia = espera.
  5. Quem parou no meio retoma a própria conversa, para não repetir publicação ou envio. Hoje a conversa só é gravada quando o trabalho termina bem ou já vinha de outra: das 19 falhas, 4 têm conversa salva.
- **Onde:** `src/fila/worker.ts`, `src/custo/gateway.ts`, `src/orquestrador/agente-cli.ts` (v3).
- **Meta:** 19 → 0 pedidos de produção perdidos por cota em 30 dias.

### B. Um nome só para cada conta no banco de cota

- **Medida:** a mesma conta aparece com dois nomes na tabela.

| Quem grava | Nome da conta inematds do Claude |
|---|---|
| Núcleo do exb | `claude-principal:claude-inematds` |
| v3 e robôs agendados | `claude:<pasta da conta>` |

- **Efeito:** suspender uma conta com `enginebridge block` só vale para o núcleo; o v3 e os robôs continuam chamando. No sentido contrário, o zelador não enxerga a recusa que o v3 já anotou.
- **Quem fica fora da trava:**
  - o inemaccbot, que não consulta cota em nenhum ponto;
  - o resumo de conversas do próprio v3 (`claudeResumidor`), que abre o Claude direto, sem passar pelo gateway. Em 30 dias ele foi recusado por cota 3 vezes e não anotou a trava. Ele também não limpa o ambiente; hoje a chave de API está vazia e as recusas mostram que roda pela assinatura, mas a proteção falta.
- **Situação:** a auditoria de 18/12 já apontava os nomes diferentes e espera decisão. A novidade aqui é o tamanho do conserto e quem ficou fora da trava.
- **Mudança:** o núcleo do exb adota o nome que o v3 e os robôs já usam (função `account_pool` em `core.py`), e os nomes antigos são migrados. Depois, um arquivo de casos de teste no exb, lido pelas suítes do exb, do v3 e do `ia_motor.py`, para as três versões da regra não se afastarem.
- **Meta:** suspender uma conta no exb faz v3, robôs e zelador pararem na chamada seguinte, com teste que prove.

### C. Erro do Codex legível e com trava

- **Medida:** 8 falhas em 01/12 gravaram como motivo um erro de login do conector Magnific. O `FALHAS.md` do v3 atribui a parada à cota do Codex, mas o registro dos jobs não permite confirmar.
- **Causa:** quando o Codex sai com erro, o v3 guarda os primeiros 500 caracteres da saída de erro, que são ruído de abertura. O motivo de verdade vem na saída normal (`turn.failed`) e é descartado. Além disso, `gateway.ts` só reconhece recusa de cota do Claude.
- **Mudança:** com o Codex em erro, ler primeiro o `turn.failed`; sem ele, usar o fim da saída de erro, não o começo. Recusa com código de cota grava a trava, como no Claude. O núcleo do exb já reconhece esses códigos (`adapters.py`), mas nunca foi testado com uma recusa real: guardar a primeira que aparecer e conferir com ela.
- **Meta:** nenhuma falha do Codex com motivo que não seja o dela.

### D. Pedido longo não prende os curtos, e o complemento chega a quem está trabalhando

- **Medida:** em 14/12 o job #207082 rodou 3 h e foi encerrado pelo limite. As 7 mensagens que chegaram nesse tempo esperaram de 77 a 179 minutos. Quatro delas traziam arquivos para esse mesmo pedido.
- **Causa:** a fila `agente` roda um por vez, por memória. O complemento "do mesmo assunto" só entra depois que o pedido termina.
- **Mudança, em ordem de tamanho:**
  1. **Caixa de entrada do trabalho:** complemento e anexos vão para uma pasta do job em andamento, e o agente é instruído a olhar essa pasta entre etapas.
  2. **Vigia de trabalho mudo (mecanismo novo):** a vigia de hoje só confere se uma conversa retomada começou a responder, e depois desliga. Falta uma que acompanhe o trabalho inteiro e avise após um tempo sem atividade. Não dá para afirmar que ela pegaria o #207082.
  3. **Uma segunda vaga só para consulta curta e sem escrita.** Trabalho que altera arquivo continua um por vez, para dois agentes não mexerem na mesma pasta.
- **Cuidado:** a segunda vaga soma memória. Medir antes, e só ligar se 1 e 2 não bastarem.
- **Meta:** nenhuma pergunta curta esperando mais de 10 minutos.

### E. Decidir o papel do inemaccbot e, só depois, arrumar a ligação

Como está a ligação hoje:

| Ponto | Situação |
|---|---|
| Entrada | Não há. Em 20/11 foram escritos 5 scripts avulsos que importam o código interno do bot e gravam no banco dele. Um deles gravou a hora na unidade errada e o trabalho ficou marcado para o futuro |
| Origem do pedido | Descoberta por palavras no texto ("pedido #…", "job #…"). Um pedido escrito de outro jeito perde o caminho de volta |
| Aprovação | O aviso pede `/aprovar`, mas o v3 não tem esse comando para fluxos. A resposta precisa ser dada no outro bot |
| Lembrete de aprovação | O painel mostra e o relatório das 08:00 conta, sem insistir. Exemplo: o fluxo MVD#194, nascido no próprio inemaccbot, espera desde 17/12 |

Opções:

| Opção | O que muda | Custo |
|---|---|---|
| **1. Manter só para os comandos próprios** (recomendo) | v3 manda trabalho longo para o `continua`, como já faz. O inemaccbot segue com `/musicavideo`, `/r7ex` e afins | Quase zero: registrar a decisão |
| 2. Virar o executor de produção do v3 | Precisa de entrada oficial, campo de origem, aprovação pelo v3, cota e limpeza de ambiente | Médio |
| 3. Levar as fases para dentro do v3 e aposentar o bot | Um código de fila só | Grande |

**Ideia do Nei (24/12), para desenhar:** o inemaccbot ter um equivalente para o Jarvis e para o que roda no terminal. Leitura inicial: uma lista só de trabalhos, com fases, aprovação e retomada, em que entram o pedido do Telegram, o do painel e a sessão do terminal. O painel já mostra sessões, filas e o `continua`; o que falta é a parte de agir, ou seja, aprovar, retomar e cancelar do mesmo lugar. Isso muda a recomendação abaixo e precisa de um desenho antes de código.

Sem essa ideia, recomendo a 1 porque é o que o uso já mostra: 9 trabalhos em dezembro, enquanto o `continua` leva a produção demorada. A 2 só se paga se você quiser aprovar etapa por etapa pelo Telegram com frequência.

### F. O que cada cópia da fila tem e a outra não

| Proteção | v3 | inemaccbot |
|---|---|---|
| Respeita a trava de cota | Sim | **Não** |
| Tira chaves de API do ambiente antes de abrir o Claude ou o Codex | Sim, menos no resumo de conversas | **Não** (hoje não há chave dessas no `.env` dele; é risco futuro) |
| Limite de memória próprio por agente | Sim (16 GB) | **Não**: divide os 8 GB do serviço |
| Vigia de conversa retomada que não responde | Sim | **Não** |
| Conta do Codex lida na hora da chamada | Sim | **Não**: só ao reiniciar |
| Grava o modelo exato e a versão do programa | Só o modelo, e só desde 22/12 | Sim |

- **Mudança:** levar para o v3 o registro da versão do programa. Dos 185 trabalhos, 105, mais antigos, estão gravados só como `sonnet`.
- Com a opção 1 da proposta E, no inemaccbot bastam a trava de cota e a limpeza do ambiente.
- Não recomendo criar uma biblioteca comum agora: o ganho é pequeno com 9 trabalhos por mês de um lado.

### G. Limpar a tabela de trabalhos do v3

- **Medida:** 93% das 238.804 linhas são duas tarefas de minuto em minuto (`lembretes` e `resumo-sessoes`), quase sempre sem nada a fazer: o resumo respondeu "nada a resumir" em 43.139 de 43.199 vezes no mês. A tabela nunca é limpa.
- **Efeito hoje:** nenhum atraso medido. O custo é ruído: os 185 trabalhos de verdade ficam escondidos em 91 mil linhas por mês.
- **Mudança:** só criar o trabalho quando houver lembrete ou conversa a resumir, e apagar tarefa interna concluída há mais de 7 dias. Pedidos seus nunca são apagados.
- **Meta:** menos de 5 mil linhas novas por mês.

### H. Cópias do `ia_motor.py` à vista

- **Medida:** 48 cópias em 7 versões. Três delas, as do publicador (`yt-pub-x3` e os dois `yt-pub-livesx`), estão sem a soltura automática de 22/12 e podem ficar presas numa trava falsa.
- **Situação:** as cópias em versões diferentes já estavam na auditoria de 18/12; as três sem a soltura são achado novo.
- **Mudança:** atualizar essas três. Depois, o exb guarda a versão de referência e o `motor-troca status` mostra quem está atrasado. Cada projeto continua com a sua cópia, porque muitos são públicos e precisam funcionar sozinhos.
- **Meta:** nenhuma cópia sem a regra de cota em vigor.

---

## 4. Ordem sugerida

| Ordem | Proposta | Tamanho | Depende de |
|---|---|---|---|
| 1 | **C.** Erro do Codex legível | Pequeno | — |
| 2 | **B.** Um nome por conta | Pequeno | — |
| 3 | **A.** Pedido espera a cota | Médio | B e C, para esperar pelo motivo certo |
| 4 | **H.** Três cópias atrasadas | Pequeno | — |
| 5 | **D.** Caixa de entrada e aviso de trabalho mudo | Médio | — |
| 6 | **G.** Limpeza da tabela | Pequeno | — |
| 7 | **E e F.** Papel do inemaccbot | Conforme a opção | Sua decisão |

A é a de maior ganho, mas C e B vêm antes por serem pequenas e porque A depende de saber que a recusa é mesmo de cota.

**Não recomendo:** outro orquestrador, outra fila, outro painel, nem passar o agente do v3 pelo `run` do exb. O `run` foi feito para texto curto, sem ferramentas, e o agente do v3 precisa delas.

---

## 5. O que só você decide

1. **Reserva do agente quando o Claude acaba.** Decidido em 24/12: se houver reserva configurada, ela assume; sem reserva, só avisa. Falta escolher qual no painel. Conversa com a sua ideia de 16/11 (avisar em 90% e trocar em 98%, em `CHAVEAMENTO-PREVENTIVO.md`): a proposta A cuida da cota que já acabou; aquela evita chegar lá.
2. **Papel do inemaccbot:** opção 1, 2 ou 3 da proposta E. Sugestão: 1.
3. **Nível do agente principal.** No Claude, ele roda no nível MENOR (Sonnet); no Codex, no TOPO. Ele leva 93% dos trabalhos, inclusive criar projeto e guia, enquanto os especialistas rodam em Opus. Não medi se isso piora o resultado. Sugestão: repetir 10 pedidos de produção nos dois níveis e comparar antes de mudar, porque um nível maior gasta a cota mais rápido.
4. **Modelo de decisão (Jev).** Você já escolheu o Jev em 22/12. Falta decidir se ele passa a decidir ou continua só observando. Em 30 dias foram 129 consultas; os 13 erros são de 21 e 22/12, e não houve outro desde então. Nas 116 válidas, concordou com o roteador em 27, o que não prova quem errou. Sugestão: conferir 30 discordâncias à mão antes de ligar.

---

## 6. O que não consegui estabelecer

- Por que o job #207082 ficou 3 horas sem terminar: não há conversa salva nele.
- A causa das 8 falhas do Codex em 01/12, pelo motivo da proposta C.
- Quantos pedidos perdidos por cota você refez à mão. Confirmei só os quatro de 16/12.
- Se o portão do inemaccbot chega bem ao v3 na prática: não encontrei aviso real desse tipo no registro atual de avisos.

## 7. Já proposto antes, esperando decisão

| Origem | O quê | Aqui |
|---|---|---|
| Auditoria de 18/12 | Uma guarda de cota só, com os mesmos nomes de conta | Proposta B |
| Auditoria de 18/12 | Cópias divergentes do `ia_motor.py` | Proposta H |
| `CHAVEAMENTO-PREVENTIVO.md`, 16/11 | Avisar em 90% da cota e trocar em 98% | Decisão 1 |

## 8. Já resolvido, não repropor

- Trava de cota que se solta sozinha (22/12).
- `continua` espera a cota do HeyGen e a do Claude antes de abrir sessão (16 e 22/12).
- Filtro de avisos do v3 (22/12). A medição do efeito está marcada para 05 a 09/01/2027.
- Achados de segurança da auditoria de 18/12: seguem no documento dela, que não é público.
