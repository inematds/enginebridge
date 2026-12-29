# Proposta: chaveamento preventivo por consumo de cota

## Decidido em 26/12/2026

O Nei aprovou: "pode ativar o 90-98, mas veja nos paineis um lugar pra mim mexer nestes numeros e ligar ou desligar". Como ficou (`scripts/chaveamento`, timer `exb-chaveamento` a cada 5 min):

- **Números e botões:** `~/.config/inema/chaveamento.json`, mudado na Central (menu Limites de uso). Nunca no `modelos.env`.
- **Qual limite manda:** semana geral e janela de 5 horas. Limite de um modelo só (ex.: Fable) aparece no painel e não dispara troca.
- **Leitura do Claude:** consulta de uso na internet a cada 5 min, com o login da assinatura, a mesma da barra de status (Nei, 26/12/2026: "vc nao tem outra maneira de consultar entao faca isso"). Só lê a porcentagem: sem chave de API, sem modelo, sem gasto de cota. Dispensa a consulta se a leitura tem menos de 4 min; recusa (429) espera 30 min. Login vencido não é renovado pelo vigia (mexer nele poderia derrubar a conta): vale a última leitura até o Claude ser usado de novo naquela conta (na `inematds`, o pedido diário abaixo cuida disso).
- **Pedido diário na conta guardada** (Nei, 26/12/2026: "sim, pode usar a inematds uma vez por dia"): com o login curto vencido, a leitura envelhece e a conta deixa de ser destino. Uma vez a cada 24 h, um pedido mínimo na `inematds` faz o Claude renovar o login. Gasta um pouco da cota dela. Vale só para a `inematds`; outra conta precisa de novo OK. Falha avisa no v3 e só tenta de novo no dia seguinte.
- **Leitura do Codex e recusas:** só dos registros locais (sessões do Codex e trava de cota). Leitura com mais de 30 min da conta em uso (ou de um dia, na conta guardada) = desconhecida: não dispara nada; se a conta recusar por cota, a trava dispara a troca.
- **Aos 90%:** avisa uma vez por conta e janela. Opção de segurar trabalhos longos (as sessões que o vigia `continua` abre); ligada pelo Nei em 26/12/2026 ("sim"). O que já está rodando continua; as novas esperam o uso baixar ou a troca de conta.
- **Aos 98%:** 1) outra conta do mesmo motor, com folga; 2) se nenhuma tiver, o outro motor (botão próprio), com cópia exata dos arquivos para voltar igual; 3) sem destino, não troca e avisa.
- **Volta:** sozinha quando a janela da conta original renova (botão próprio). Se o Nei trocar à mão no meio, vale a escolha dele: se a conta escolhida já estava cheia, nada muda até ela renovar.
- **Codex nei nunca é destino** (conta banida em 04/11/2026).
- **Não muda:** o que já está rodando, terminais abertos, imagem e API. Tradutor, crítico e revisor não mudam na troca de motor (ficam no `modelos.env`). Na troca de conta do Claude, crítico e revisor ficam na conta escrita lá; na do Codex, seguem a conta em uso.
- **Quem confere** (Nei, 29/12/2026): se a troca tira a conferência cruzada, ou deixa crítico ou revisor na conta cheia, o aviso no v3 pergunta quem vai atender e aponta a tela da Central. O vigia nunca grava essa escolha. Com um motor sem cota em todas as contas não há como cruzar: a escolha é seguir no mesmo motor (outro modelo ou esforço) até ele renovar. Sem resposta, as peças seguem. Na volta, papel mudado no meio continua como foi escolhido, e o aviso diz como era.

O texto abaixo é a proposta original, de 16/11/2026.

---

Registrado a pedido do Nei em 16/11/2026. Os percentuais abaixo representam cota consumida, não cota restante. Nenhuma mudança em serviços, configuração global ou assinaturas foi autorizada por esta anotação.

## Faixas propostas pelo Nei

| Consumo da cota | Comportamento a discutir |
|---|---|
| Abaixo de 90% | Manter a política normal de perfis e etapas. |
| A partir de 90% e abaixo de 98% | Analisar a situação e emitir alerta de atenção. Aplicar a política do usuário para execuções longas: permitir, impedir novos trabalhos longos, deixar só trabalhos curtos ou encaminhar os longos para o próximo provedor autorizado. |
| A partir de 98% | Chavear todos os novos trabalhos compatíveis para o próximo provedor autorizado. Se não houver alternativa apta, deixar pendente e alertar. |

O usuário deve poder definir o que pode ou não executar de forma longa após 90%, por sistema, etapa ou perfil. Antecipar o envio de trabalhos longos ao próximo provedor é uma opção configurável; não precisa esperar esgotar a conta. A intenção é preservar uma reserva para tarefas curtas e evitar que um trabalho longo pare no meio.

## Pontos a decidir antes de desenvolver

- Como obter o percentual com fonte confiável: assinatura, conta, janela de uso e horário de renovação. Algumas contas têm limites compartilhados entre modelos e várias janelas; definir qual janela governa a política. Se não houver leitura disponível, registrar estado desconhecido ou uma estimativa identificada, sem inventar um percentual exato.
- O que caracteriza trabalho curto ou longo: estimativa de tokens, quantidade de etapas, tempo e histórico. Duração sozinha pode não prever consumo. O usuário poderá definir exceções e prioridades.
- Quais políticas ficam disponíveis em 90%: permitir longos, pausar longos, manter apenas curtos ou encaminhar longos. Definir precedência entre regra global e exceções por sistema/etapa/perfil.
- Como selecionar e conferir o destino: login, cota própria, capacidade, modelo/esforço, ferramentas exigidas e autorização. Mesmo provedor/modelo diferente pode compartilhar a mesma cota; não tratar isso como uma reserva independente.
- O alcance de “todos em 98%”: a intenção é encaminhar todos os novos trabalhos, mas etapas fixadas, capacidades exclusivas e permissões precisam de regra explícita. Não substituir uma ferramenta incompatível nem habilitar API por causa do limiar.
- O que fazer com execuções em andamento e trabalhos já na fila: por padrão da proposta, não matar nem repetir uma ação iniciada. Discutir pontos seguros de parada/retomada e rever admissão antes da próxima etapa. Efeitos externos precisam de reconciliação para evitar duplicação.
- Canal e frequência do alerta: destino definido pelo usuário, mensagem com conta/janela, consumo, renovação e ação tomada; evitar alertas repetidos em cada chamada.
- Como voltar ao provedor original após renovação: conferir recuperação, evitar alternância constante perto dos limites e definir retorno automático ou manual.
- Como considerar o consumo ainda em andamento, concorrência e dados antigos, para evitar admitir vários trabalhos longos imediatamente antes do limiar.

## Princípios a preservar

A comparação com os limiares, a admissão e a troca devem funcionar em código local, sem precisar de tokens da conta esgotada para decidir. A execução no destino consome a cota do destino. Uma análise adicional por IA pode ser opcional, sem se tornar dependência do mecanismo de troca.

Manter Claude/Codex pela assinatura. Esta proposta não autoriza consultas por APIs não autorizadas nem a ativação do OpenRouter. Aplicar somente aos consumidores integrados ao EngineBridge; chamadas diretas fora dele não mudam automaticamente.

## Próxima conversa

Escolher a fonte de medição, definir curto/longo e as opções de política, desenhar exemplos de 90% e 98% e só depois aprovar implementação e testes. Relacionado: [plano de adoção](ADOCAO.md) e [arquitetura atual](ARQUITETURA.md).
