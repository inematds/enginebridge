# EngineBridge

[![EngineBridge](guia/assets/banner-en.jpg)](https://inematds.github.io/enginebridge/guia/en/)

**[Português](README.md) · [English](README.en.md) · [Español](README.es.md)**

## What it is

Your automation can stop when a subscription reaches its quota, even if another one is available. EngineBridge is a local tool for choosing which AI engine handles each stage and using a declared alternative when allowed. It is for people who maintain bots, scripts, and routines with Claude Code and Codex. You define profiles, models, and effort; the program resolves the choice without consulting an AI. Running text requires Python and subscription-authenticated programs.

**Version 1.11.11 — functional local core; integration with real systems is still pending.**

[Complete guide](https://inematds.github.io/enginebridge/guia/en/) · [Architecture](docs/ARQUITETURA.md) (Portuguese) · [Adoption plan](docs/ADOCAO.md) (Portuguese) · [References and Astra review](docs/REFERENCIAS.md) (Portuguese)

## Install and verify

```bash
git clone https://github.com/inematds/enginebridge.git
cd enginebridge
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
python3 -m enginebridge resolve --project demonstracao --stage roteiro
```

Requires Python 3.11+ and PyYAML 6. The demonstration profiles use explicit models and can be resolved without signing in. Inherited levels use `~/.config/inema/modelos.env`; on another machine, configure `modelos_env` and the executable paths in the YAML. Resolution does not check whether the model is available in the subscription.

## Simulate a switch without consuming models

```bash
printf 'Create a short script.' | python3 -m enginebridge --state .state/demo.sqlite run --project demonstracao --stage roteiro --simulate --fail-first
python3 -m enginebridge --state .state/demo.sqlite status
```

The simulation produces a quota rejection in Codex, records a temporary suspension in SQLite, and delivers the same request to the mock Claude executor. The `simulado` field distinguishes this output from a real run. It does not modify services, check balances, or call models.

## How much it costs

The guide and the kit are free. To generate text, you need a Claude Code or Codex subscription; to switch from one to the other, you need both. The kit does not use an API key or charge per use. Check the price on each one's official website.

- **🧠 AI:** Claude Code or Codex responds to the text you send with the run command. Each real request uses up the limit of the chosen subscription.
- **⚙️ Software, no AI:** Choosing the engine, simulating the switch, checking the status, and blocking an account. Everything runs in Python on your computer, without calling an AI.
- **🔌 External service:** No model API is used. The optional Claude usage check accesses the internet, but it only reads the quota and does not call a model.

## What’s in the kit

This kit helps you define which AI handles each stage of your automation and use the alternative you declared when a subscription reaches its quota. Here’s what you get:

**The main parts**

- **[Engine selector](enginebridge/core.py)**: shows which AI, model, and effort each stage will use, without calling any AI or checking the remaining quota.
- **[Text runner](enginebridge/adapters.py)**: sends the request to Claude Code or Codex through the subscription and returns text only, with the AI's tools turned off.
- **[Per-account quota control](enginebridge/state.py)**: keeps track of which accounts are suspended and lets one job through at a time on each.
- **[Terminal commands](enginebridge/cli.py)**: simulate a quota shortage, change the preferred engine, and suspend or release an account.
- **[Rules file](config/enginebridge.yaml)**: brings together engines, profiles, projects, stages, and alternatives in a file you edit.
- **[Tier template](config/modelos.example.env)**: provides an example with the model and effort of the executor tier for Claude and Codex.

**What's included**

- **[Claude account switcher](scripts/claude-conta)**: switches between two accounts and shows login, usage, and open sessions; the names are hardcoded and need adapting, on Linux.
- **[Per-service switching panel](scripts/motor-troca)**: shows and switches the engine and account for each service; the list is the one for INEMA's systems and serves as a template to adapt.
- **[Limit watcher](scripts/chaveamento)**: every 5 minutes it checks how much each account has used, warns at 90% and moves new work to another account at 98%; the numbers and the on/off switch live in one file.
- **[Usage examples](examples/)**: show how a Python program and a terminal script look up the choice, without calling an AI.
- **[Automated tests](tests/test_bridge.py)**: check selection, quota-based switching, blocks, and errors with dummy programs, without using up a subscription.
- **[Supporting documents](docs/)**: explain the architecture, the plan for adopting it gradually, and future ideas that aren't ready yet.

## Prepare accounts on a new machine

Install Claude Code and Codex, authenticate through your subscriptions in the terminal, and set `binario` in the YAML. Never use an API key. The optional `conta_env` field points to a data file with the account folder: `CODEX_HOME=/path` for Codex and `CLAUDE_CONFIG_DIR=/path` for Claude. Without the variable, each program uses its default folder. Quota follows the account: each folder gets its own pool (`claude:~/.claude-inematds`), and blocking the base pool suspends every account of that engine.

```bash
codex login
claude auth login
mkdir -p ~/.config/inema
test -f ~/.config/inema/modelos.env || cp config/modelos.example.env ~/.config/inema/modelos.env
```

The example models file is copied only if no central configuration exists. The `demonstracao/padrao` stage inherits the global engine and lets you observe the switch with `prefer`; roteiro and crítica remain tied to fixed profiles.

## Two Claude accounts: set up, maintain, and switch

Each Claude Code subscription uses its own login folder: the first in the default folder `~/.claude`, the second in `~/.claude-inematds`. Both stay logged in at the same time and remain separate. `claude-conta` chooses which one is used by default; in Codex, `codex-conta` serves the same purpose.

1. 🧠 Create the second account's folder, with links to rules, hooks, skills, agents, plugins, and memory: `claude-conta preparar inematds`.
2. 🧠 Sign in with your subscription in that folder, once: `CLAUDE_CONFIG_DIR=~/.claude-inematds claude auth login --claudeai --email <e-mail>`. If the browser does not open, copy the printed link, authorize with the right account, and paste the code into the terminal.
3. ⚙️ Check the logins and usage for each account: `claude-conta` and `claude-conta uso`.
4. 🧠 Switch the default: `claude-conta inematds` (or `claude-conta nei` to switch back). This applies to new terminals, timers, services started afterward, and EngineBridge; `--reinicia` also restarts services that are always running.
5. 🧠 Use the other account for just one session without changing the default: `CLAUDE_CONFIG_DIR=~/.claude-inematds claude`.
6. ⚙️ EngineBridge reads the selection from the claude engine's `conta_env`, gives each account its own quota pool (`claude:~/.claude-inematds`), and rejects work resolved under the previous account ("Conta alterada").
7. 🧠 View and switch the engine and account of each service: `scripts/motor-troca status`, `motor-troca motor <exb|v3|inemaccbot|aventuras|continua|todos> <claude|codex>`; a single stage: `motor-troca etapa ag:<system> <stage> <claude|codex> <SUPER|TOPO|EXECUTOR|MENOR> <effort|nivel>`, `motor-troca conta <claude|codex> <conta>` or `motor-troca tudo <claude|codex> <conta>`. The same buttons are in the EngineBridge card of the Jarvis dashboard (v3). Switching accounts restarts the always-on bots within 3 s; a busy service is left out and a warning is shown.

The status bar shows `cc:` and `cx:` with the Claude and Codex account for each session. Sessions and services that are already open stay on the old account until restarted. The account in the default folder is used without the `CLAUDE_CONFIG_DIR` variable: with it, Claude would read a different state file and lose its connectors. Connectors with their own login (MCP) require signing in again in the new folder.

### Switch accounts before the limit runs out

1. ⚙️ The `exb-chaveamento` timer runs `scripts/chaveamento` every 5 minutes. It queries the usage of the Claude accounts over the internet, with the subscription login (no API key, no model, no quota spent), and reads the Codex sessions and the quota lock on this machine. It works with all terminals closed.
2. 🧠 Numbers and buttons: Central, **Limites de uso** (Usage limits) menu (writes `~/.config/inema/chaveamento.json`). Without the file, it stays off.
3. ⚙️ At 90%, a warning on v3 and, with the "segurar" (hold) option on, `continua` opens no new long sessions until usage drops or the account switches. At 98%, new jobs go to another account on the same engine; if none has headroom, to the other engine. When the limit resets, it switches back on its own.
4. 🧠 An account chosen by hand stands: it does not undo your choice.
5. ⚙️ Once a day, it makes a minimal request on the standby account (`inematds`), through the subscription, so that Claude renews its login. This spends a bit of that account's quota and incurs no charge.

**Why the daily request exists:** the Claude login lasts about 8 hours and only Claude itself renews it, when the account is used. Without a valid login, usage cannot be queried; once the reading is more than 24 hours old, the account no longer serves as a backup and, at the limit, jobs would go to Codex.

| What it does | Uses internet | Spends quota | Incurs charges |
|---|---|---|---|
| Query Claude usage, every 5 minutes | yes | no | no |
| Read the Codex sessions and the quota lock, every 5 minutes | no | no | no |
| Minimal request on the standby account, once a day | yes | a little | no |

The daily request only happens with switching turned on, the account on standby and the login expired. It runs without tools or hooks, with the `INEMA_CLAUDE_MENOR` model from `modelos.env`. If it fails, it sends a warning on v3 and tries again the next day; a refusal because the limit is full is only logged. The allowed accounts are listed in `USO_DIARIO`, in `scripts/chaveamento`. To stop everything, turn off switching in Central.

```bash
scripts/chaveamento --seco     # shows each account's usage and what it would do, without changing anything
scripts/chaveamento --ver      # last recorded status
cp scripts/exb-chaveamento.{service,timer} ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now exb-chaveamento.timer
```

### Second account login, one time only

You perform the login in your own terminal because this authorizes the subscription. Tested on 20/11/2026 on a machine where the browser does not open automatically:

1. In a terminal outside Claude, with the window wide enough that the link does not wrap, run `CLAUDE_CONFIG_DIR=~/.claude-inematds claude auth login --claudeai --email <e-mail-da-conta>`.
2. The command prints a `https://claude.ai/oauth/authorize?...` link and waits. Do not close it or press Enter.
3. Copy the entire link and open it in any browser. Use a private window or your phone if the browser is already logged into the other account, and check that the page shows the correct account before clicking Authorize.
4. The page shows a code. Paste the entire code, including the part after `#`, into the same terminal that is waiting, then press Enter. Pasting it into Claude chat will not work: the code is valid only for that command, once, and expires within a few minutes.
5. Check with `claude-conta`: the new folder should show the second account's email. If it shows "(sem login)", repeat from step 1 and use the new code.

### Switch accounts with open sessions (quota ran out mid-session)

An open session does not switch accounts by itself. Close and reopen each one under the new account; the conversation continues because both accounts use the same conversation folder (`~/.claude-inematds/projects` is a link to `~/.claude/projects`). Tested on 21/11/2026, with inematds at its 5 h limit:

1. 🧠 Choose the account: `claude-conta nei` (or `claude-conta inematds`). Check the available quota first with `claude-conta uso`.
2. ⚙️ See which sessions are open, in which terminal and account, and which have been closed: `claude-conta sessoes` (or `claude-conta sessoes ~/projetos/<pasta>`). It shows the id and last request for each; `← esta` marks the session from which the command was run.
3. 🧠 In each terminal: exit with `/exit` and, in the same folder, run `unset CLAUDE_CONFIG_DIR CLAUDE_CONTA_AUTO` (only if the terminal was using the other account) and `claude --resume <id>`.
4. 🧠 Check the status bar: `cc:nei` (or `cc:inematds`).

Do not use `claude --continue` when there is more than one session in the same folder: it opens the folder’s most recent conversation, which may be a different one. With the id, `--resume` opens the correct session; without the id, it shows the list to choose from.

### Which account does the watcher use when it resumes a job?

The `continua` watcher (`~/projetos/wifi/continua`) resumes a job registered with `CONTINUAR.md` by opening a new Claude session under the subscription. It uses the account selected in `claude-conta` **when it opens that session**. The job record does not store the account that registered it. Verified in the code on December 17, 2026.

1. ⚙️ The watcher runs on a systemd timer. Each run starts a new process and reads the current systemd environment. `claude-conta` sets `CLAUDE_CONFIG_DIR` there for the inematds account and unsets it for the nei account, which uses the default directory `~/.claude`.
2. ⚙️ The new session starts through `systemd-run --user`, which also reads its environment from systemd independently of the terminal where you were working.
3. ⚙️ The executor (`ia_motor.py`) strips API keys from the environment and preserves `CLAUDE_CONFIG_DIR`. Quota tracking uses the same account directory.

If you were working under inematds, registered the job, and then ran `claude-conta nei`, the watcher resumes the job under **nei**.

- A job that has already resumed finishes under the account it resumed with.
- Your existing terminal keeps using the old account until you close it.
- The watcher's next run picks up the change automatically, without `--reinicia`.
- If an account runs out of quota, selecting the other account makes subsequent jobs resume under that account. When a job paused due to quota resumes, it uses whichever account is selected at that time.

```bash
claude-conta                                        # selected account and what systemd sees now
claude-conta nei                                    # resume subsequent jobs under nei
claude-conta inematds                               # resume subsequent jobs under inematds
python3 ~/projetos/wifi/continua/continua.py --status
```

**Pending:** cron jobs and other direct callers of `claude` do not follow the choice yet. Next step: have all of them read the active account, then let EngineBridge hold an active account and secondary accounts, using a secondary one when the active account hits its quota.

## Global preference and exceptions

```bash
python3 -m enginebridge prefer claude
python3 -m enginebridge resolve --project demonstracao --stage padrao
python3 -m enginebridge prefer codex
python3 -m enginebridge resolve --project demonstracao --stage padrao
```

`prefer` modifies only this YAML and preserves comments. Stages with an explicit `perfil` or `motor` remain fixed; the global switch affects stages without that choice. Inherited model and effort settings continue to come from the existing central source. Effort does not measure quality equivalence between model families.

```bash
python3 -m enginebridge --state .state/demo.sqlite block --pool codex-principal
python3 -m enginebridge --state .state/demo.sqlite unblock --pool codex-principal
```

Suspending an account prevents new admissions in EngineBridge, including for jobs that have already been resolved. Manually removing the block preserves any temporary quota suspension. By default, state is stored in `~/.local/state/enginebridge/state.sqlite`; all consumers on the same machine must share this path and configuration. Do not put this SQLite database on a network drive.

## Run text through your subscription

```bash
printf 'Reply with one sentence about profiles by stage.' | python3 -m enginebridge run --project demonstracao --stage roteiro
```

This command uses the selected subscription. It runs Claude Code or Codex in a temporary directory, without personal MCP, an enabled shell, or a shared native session. API credentials are removed from the environment. It does not run agent workflows, publishing, image generation, or translation. The binaries must accept the arguments documented by the adapter; local tests use mock executables and do not verify sign-in or the real operation of either CLI.

## Continuity contract

- Selection by call, stage, project, and global preference, always subject to permissions and fixed stages.
- An explicit alternative for fixed stages; for open stages, project-level or global alternatives.
- Quota shared by account (`quota_pool`), regardless of model name; one simultaneous run per pool in this core.
- A structured quota rejection, with no partial response or tools, allows trying the alternative and persisting the temporary suspension.
- A local error, timeout, prose-only error message, or result rejected by the validator stops the work without an automatic retry.
- Each job stores a resolved copy of the models; urgent blocks and account changes are checked before each attempt.

Examples of Python and CLI usage are in `examples/`. There is no active integration with OpenPCBotV3, Refazvideo, or cron jobs. OpenRouter is listed as a disabled future extension; this version has no API adapter, even if someone changes `habilitado` in the YAML.

## Development

```bash
python3 -m compileall -q enginebridge examples tests
python3 -m unittest discover -s tests -v
python3 -m enginebridge --version
```

[MIT License](LICENSE). The design reuses references to independent providers from WiFi and the Astra review, preserved in `docs/`.
