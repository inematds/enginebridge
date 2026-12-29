// Modelo falso local: lista o que o Codex instalado oferece ao modelo com os argumentos do exb. Não chama serviço nem gasta cota.
// Uso: node tests/sonda_codex.mjs <pasta do repo>  (ou EXB_SONDA_CODEX=1 na suíte)
import { createServer } from 'node:http'; import { spawn, execFileSync } from 'node:child_process'; import { mkdtempSync } from 'node:fs'; import { join } from 'node:path'; import { tmpdir } from 'node:os'
const eb = process.argv[2]
const args = JSON.parse(execFileSync('python3', ['-c', `import sys,json;sys.path.insert(0,${JSON.stringify(eb)});from enginebridge.adapters import command;print(json.dumps(command({'motor':'codex','binario':'codex','modelo':'gpt-6.2-sol','esforco':'low'})))`])).slice(1, -1)
const limpos = args.filter((x, i) => ![x, args[i + 1]].some((y, k) => /^(forced_login_method|model_provider)=/.test(y ?? '') && (k === 0 || x === '-c')))
let diretas = null, internas = null
const abre = (x, g = '') => (x.tools ? x.tools.flatMap((y) => abre(y, `${g}${x.name}.`)) : [g + (x.name ?? x.type)])
const srv = createServer((q, s) => { let b = ''; q.on('data', (d) => (b += d)); q.on('end', () => {
  let j; try { j = JSON.parse(b) } catch { s.writeHead(404); return s.end() }
  diretas ??= [...(j.tools ?? []), ...(j.input ?? []).flatMap((x) => x.tools ?? [])].flatMap((x) => abre(x))
  const volta = (j.input ?? []).find((x) => /tool_call_output/.test(x.type)); if (volta) internas = JSON.stringify(volta.output)
  const item = volta ? { type: 'message', role: 'assistant', id: 'm1', content: [{ type: 'output_text', text: '{}' }] } : { type: 'custom_tool_call', id: 'c1', call_id: 'c1', name: 'exec', namespace: 'functions', input: 'text("LISTA:" + ALL_TOOLS.map((t) => t.name).join(",") + ":FIM")' }
  s.writeHead(200, { 'content-type': 'text/event-stream' })
  for (const e of [{ type: 'response.created', response: { id: 'r' } }, { type: 'response.output_item.done', output_index: 0, item }, { type: 'response.completed', response: { id: 'r', output: [item], usage: { input_tokens: 1, output_tokens: 1, total_tokens: 2 } } }]) s.write(`event: ${e.type}\ndata: ${JSON.stringify(e)}\n\n`)
  s.end() }) })
await new Promise((f) => srv.listen(0, '127.0.0.1', f))
const casa = mkdtempSync(join(tmpdir(), 'exb-sonda-'))
const c = spawn('codex', [...limpos, '-c', `model_providers.falso={name="falso",base_url="http://127.0.0.1:${srv.address().port}/v1",wire_api="responses",request_max_retries=0,stream_max_retries=0}`, '-c', 'model_provider="falso"', '-'], { cwd: casa, env: { PATH: process.env.PATH, HOME: casa, CODEX_HOME: casa }, stdio: ['pipe', 'pipe', 'pipe'] })
let err = '', out = ''; c.stderr.on('data', (d) => (err += d)); c.stdout.on('data', (d) => (out += d)); c.stdin.end('oi'); setTimeout(() => c.kill('SIGKILL'), 20000).unref()
await new Promise((f) => c.on('close', f)); srv.close(); srv.closeAllConnections()
console.log(JSON.stringify({ diretas, exec: internas, erro: diretas ? null : err.slice(-400) }))
