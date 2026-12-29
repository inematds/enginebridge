# Proposta: APIs e provedores independentes (OpenRouter e outros)

Registrado a pedido do Nei em 17/11/2026. **Ponto para mais adiante; não implementado nem autorizado.** Nada aqui muda `habilitado`, código ou chaves. A regra dura continua: API só com autorização explícita do Nei por serviço e finalidade.

## O que já existe fora do EngineBridge

- `ia_motor.py` (método do WiFi, `~/projetos/wifi/provedores-independentes/`) já tem adaptadores de API Anthropic (Messages), OpenAI (Responses) e OpenRouter (Chat Completions).
- Gate atual: `api.autorizada` + texto `autorizacao` + `etapas_autorizadas`; autorização Anthropic não libera OpenAI/OpenRouter.
- Em uso real só no gitbombando (API Anthropic, cinco etapas autorizadas). OpenAI e OpenRouter: só simulados.
- `modelos.env` já declara `INEMA_OPENROUTER_<NIVEL>` (IDs `anthropic/...`).

Portanto o executor de API existe; o que falta é **política**, não transporte.

## O que o EngineBridge precisaria acrescentar

1. **Autorização por serviço + finalidade + etapa**, com origem registrada (data e frase do Nei). Config sozinha nunca autoriza.
2. **Teto de gasto** por dia/mês e por trabalho, com contador local; ao bater, bloquear e alertar.
3. **Nunca fallback automático de assinatura para API.** Cota esgotada na assinatura não libera API. Se um dia for desejado, exige regra própria aprovada.
4. **Somente etapas texto/visão.** API não executa MCP, agente, `image_gen` nem ferramentas do CLI.
5. **Pool próprio por chave/conta** (`quota_pool`), separado das assinaturas.
6. **Registro de custo informado pelo provedor**, sem inferir zero.
7. **Modelo na API ≠ modelo na assinatura**: ID e acesso podem diferir; validar por etapa.

## Decidir antes de desenvolver

- Reaproveitar os adaptadores do `ia_motor.py` ou chamar o `ia_motor.py` como executor.
- Quais etapas fazem sentido em API (ex.: classificação barata, tarefas sem ferramentas).
- OpenRouter como agregador: quais modelos, roteamento do provedor, política de dados.
- Outros independentes (ex.: modelos locais via Ollama já aprovados) entram pela mesma política; modelo local novo segue a regra de aprovação.

## Terceira opção da chave (Nei, 29/12/2026: guardar, não fazer agora)

Hoje a chave só conhece Claude e Codex. Sugestão registrada, não aprovada para construir: **OpenCode como terceiro motor, com o modelo escolhido por variável** (Ollama ou OpenRouter por trás).

| Caminho | A favor | Contra |
|---|---|---|
| OpenCode | texto e agente; já instalado; `opencode-distri` tem travas | mais uma peça; o runner do inemaccbot (`docs/motor-opencode.md`) nunca rodou com a CLI real |
| OpenRouter direto | muitos modelos, sem usar a máquina | pago por uso; pede autorização e teto; só texto |
| Ollama direto | sem custo por uso nem cota; `qwen3.8:27b` instalado | disputa a GPU com os vídeos; só texto |

- **Ganho principal:** com um motor sem cota, a conferência continua cruzada (um escreve, o terceiro confere).
- **O perfil `assinatura` do OpenCode não conta como terceira opção:** usa o mesmo login do ChatGPT que o Codex.
- **`INEMA_OPENROUTER_*` hoje aponta para modelos Claude.** Para ser um terceiro olhar, precisa ser outra família.
- A troca automática não passa sozinha para motor pago (item 3 acima).
- Ordem sugerida: 1) OpenCode com o Qwen local em texto curto (nível MENOR); 2) conferente reserva, comparando as notas dele com as do Codex em peças antigas; 3) OpenRouter com teto por dia, só se o local não bastar.
- Onde mexer: `core.py`, `cli.py` e `adapters.py` aceitam só `claude` e `codex`; o mesmo em `motor-troca` (`MOTORES`), no `ia_motor.py` e na Central.
- Usar modelo local em finalidade nova e usar a API do OpenRouter pedem, cada um, o sim do Nei.

Relacionado: [chaveamento preventivo](CHAVEAMENTO-PREVENTIVO.md), [adoção](ADOCAO.md), [arquitetura](ARQUITETURA.md).
