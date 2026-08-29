import * as vscode from 'vscode';
import { AgentRunner, AgentRun } from './agent';
import { PythonEnv } from './pythonEnv';

const EXAMPLES: Array<{ label: string; query: string }> = [
  {
    label: 'Missing index on customer_id (full scan)',
    query: 'SELECT * FROM orders WHERE customer_id = 12345;',
  },
  {
    label: 'Missing index on status',
    query: "SELECT COUNT(*) FROM orders WHERE status = 'pending';",
  },
  {
    label: 'Function on column kills index use',
    query: "SELECT * FROM orders WHERE order_date >= '2024-01-01';",
  },
  {
    label: 'Join without supporting indexes',
    query:
      'SELECT c.name, SUM(oi.quantity) FROM customers c\n' +
      'JOIN orders o ON o.customer_id = c.id\n' +
      'JOIN order_items oi ON oi.order_id = o.id\n' +
      "WHERE c.country = 'US'\n" +
      'GROUP BY c.name;',
  },
];

/**
 * The main report panel: a webview where the user pastes a query and gets
 * the agent's markdown report. Kept dependency-free (no bundler) by using a
 * small inline HTML template + a bundled JS/HTML in the media/ dir.
 */
export class Panel {
  private static current: Panel | undefined;
  private readonly view: vscode.WebviewPanel;

  static show(
    context: vscode.ExtensionContext,
    runner: AgentRunner,
    env: PythonEnv
  ): Panel {
    if (Panel.current) {
      Panel.current.view.reveal();
      return Panel.current;
    }
    const view = vscode.window.createWebviewPanel(
      'optisql.report',
      'OptiSQL',
      vscode.ViewColumn.Beside,
      {
        enableScripts: true,
        localResourceRoots: [
          vscode.Uri.joinPath(context.extensionUri, 'media'),
        ],
      }
    );
    const panel = new Panel(view, context, runner, env);
    Panel.current = panel;
    view.onDidDispose(() => (Panel.current = undefined));
    return panel;
  }

  private constructor(
    view: vscode.WebviewPanel,
    private readonly context: vscode.ExtensionContext,
    private readonly runner: AgentRunner,
    private readonly env: PythonEnv
  ) {
    this.view = view;
    view.webview.html = this.html();
    view.webview.onDidReceiveMessage(async (msg) => {
      switch (msg.type) {
        case 'run':
          await this.run(msg.query);
          break;
        case 'generateDemo':
          await this.generateDemo();
          break;
        case 'cancel':
          this.runner.cancel();
          break;
      }
    });
  }

  /** Kick off a tuning run from an external command (e.g. tree view / editor). */
  runForPlugin(query: string): void {
    void this.run(query);
  }

  private async run(query: string) {
    if (!query.trim()) {
      this.post('log', 'Please enter a SQL query.');
      return;
    }
    this.post('start');
    try {
      const result = await this.runner.tune(query, (chunk) => {
        this.post('log', chunk);
      });
      this.post('report', result.report);
    } catch (e) {
      this.post('error', `${e}`);
    } finally {
      this.post('done');
    }
  }

  private async generateDemo() {
    this.post('log', 'Generating demo database…');
    const py = await this.env.ensureInterpreter();
    if (!py) {
      this.post('error', 'No Python interpreter available.');
      return;
    }
    const envPy = await this.env.installDeps(this.agentDir());
    const makeData = this.agentScript('make_data.py');
    if (!makeData || !envPy) {
      this.post('error', 'Demo data generator is not available.');
      return;
    }
    try {
      await this.runProcess(envPy, [makeData], this.env.storageDir);
      this.post('log', 'Demo database ready. Try a slow query below.');
    } catch (e) {
      this.post('error', `${e}`);
    }
  }

  private agentDir(): string {
    const fs = require('fs') as typeof import('fs');
    const p = require('path') as typeof import('path');
    return p.join(this.context.extensionPath, 'agent');
  }

  private agentScript(name: string): string | undefined {
    const fs = require('fs') as typeof import('fs');
    const p = require('path') as typeof import('path');
    const file = p.join(this.agentDir(), name);
    return fs.existsSync(file) ? file : undefined;
  }

  private runProcess(
    py: string,
    args: string[],
    cwd: string
  ): Promise<void> {
    const { spawn } = require('child_process') as typeof import('child_process');
    return new Promise((resolve, reject) => {
      const child = spawn(py, args, { cwd });
      let out = '';
      child.stdout.on('data', (d) => (out += d));
      child.stderr.on('data', (d) => (out += d));
      child.on('close', (code) => {
        if (code === 0) {
          resolve();
        } else {
          reject(new Error(out || `exit ${code}`));
        }
      });
      child.on('error', reject);
    });
  }

  private post(type: string, body?: string) {
    void this.view.webview.postMessage({ type, body });
  }

  private html(): string {
    const examples = EXAMPLES.map((e) => JSON.stringify(e)).join(',');
    const query = vscode.workspace
      .getConfiguration('optisql')
      .get<string>('defaultQuery', EXAMPLES[0].query);
    return /* html */ `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  :root { color-scheme: light dark; }
  body {
    font-family: var(--vscode-font-family, sans-serif);
    padding: 1rem; max-width: 60rem; margin: 0 auto;
  }
  .row { display: flex; gap: .5rem; margin-bottom: .5rem; align-items: center; }
  textarea {
    width: 100%; min-height: 5rem; resize: vertical;
    font-family: var(--vscode-editor-font-family, monospace);
    background: var(--vscode-input-background);
    color: var(--vscode-input-foreground);
    border: 1px solid var(--vscode-input-border, transparent);
    padding: .5rem;
  }
  button {
    background: var(--vscode-button-background); color: var(--vscode-button-foreground);
    border: none; padding: .4rem 1rem; cursor: pointer;
  }
  button.secondary { background: var(--vscode-button-secondaryBackground, #3a3d41); }
  button:disabled { opacity: .5; cursor: default; }
  select, input { padding: .3rem; }
  #log { font-family: monospace; color: var(--vscode-descriptionForeground); white-space: pre-wrap; }
  #report { margin-top: 1rem; line-height: 1.5; }
  #report pre { background: var(--vscode-textBlockQuote-background); padding: .5rem; overflow-x: auto; }
  #report table { border-collapse: collapse; }
  #report th, #report td { border: 1px solid var(--vscode-panel-border); padding: .3rem .6rem; }
  .hidden { display: none; }
</style>
</head>
<body>
  <h2>⚡ OptiSQL — SQL Performance-Tuning Agent</h2>
  <p id="status">Paste a slow SQL query, then click <strong>Tune</strong>.</p>

  <div class="row">
    <textarea id="query" placeholder="SELECT * FROM orders WHERE customer_id = 12345;">${query}</textarea>
  </div>

  <div class="row">
    <select id="example" title="Load an example slow query"></select>
    <button id="load">Load example</button>
    <select id="backend" title="Agent backend">
      <option value="direct">Direct API</option>
      <option value="langchain">LangChain</option>
    </select>
    <button id="run" class="primary">⚡ Tune</button>
    <button id="cancel" class="secondary" disabled>Stop</button>
    <button id="demo" class="secondary">Generate demo DB</button>
  </div>

  <div id="log" class="hidden"></div>
  <div id="report"></div>

<script>
const vscode = acquireVsCodeApi();
const examples = [${examples}];
const exSel = document.getElementById('example');
examples.forEach((e, i) => {
  const o = document.createElement('option');
  o.value = i; o.textContent = e.label; exSel.appendChild(o);
});
const q = document.getElementById('query');
const log = document.getElementById('log');
const report = document.getElementById('report');
const status = document.getElementById('status');

document.getElementById('load').addEventListener('click', () => {
  q.value = examples[exSel.value].query;
});
document.getElementById('run').addEventListener('click', () =>
  vscode.postMessage({ type: 'run', query: q.value })
);
document.getElementById('demo').addEventListener('click', () =>
  vscode.postMessage({ type: 'generateDemo' })
);
document.getElementById('cancel').addEventListener('click', () =>
  vscode.postMessage({ type: 'cancel' })
);

window.addEventListener('message', (e) => {
  const msg = e.data;
  if (msg.type === 'start') {
    log.classList.remove('hidden');
    log.textContent = '';
    report.innerHTML = '';
    status.textContent = 'Running…';
    document.getElementById('run').disabled = true;
    document.getElementById('cancel').disabled = false;
  } else if (msg.type === 'log') {
    log.textContent += msg.body || '';
  } else if (msg.type === 'report') {
    report.innerHTML = renderMarkdown(msg.body);
    status.textContent = 'Done.';
  } else if (msg.type === 'error') {
    report.innerHTML = '<p style="color:var(--vscode-errorForeground)"><strong>Error:</strong> ' + escapeHtml(msg.body) + '</p>';
    status.textContent = 'Error.';
  } else if (msg.type === 'done') {
    document.getElementById('run').disabled = false;
    document.getElementById('cancel').disabled = true;
  }
});

function escapeHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
function renderMarkdown(md) {
  // Minimal markdown → HTML (headings, code, bold, tables, lists).
  const lines = md.split(/\\r?\\n/);
  let html = ''; let inCode = false; let inTable = false;
  const esc = (s) => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  for (const ln of lines) {
    const t = ln.trim();
    if (t.startsWith('\`\`\`')) {
      html += inCode ? '</pre>' : '<pre>'; inCode = !inCode; continue;
    }
    if (inCode) { html += esc(ln) + '\\n'; continue; }
    if (t.startsWith('|') && t.endsWith('|')) { inTable = true; html += '<table>'; continue; }
    if (inTable) {
      if (!t.startsWith('|')) { html += '</table>'; inTable = false; }
      else {
        const cells = t.split('|').slice(1,-1).map((c)=>esc(c.trim().replace(/\\*\\*/g,'')));
        if (!/^[-:]+$/.test(cells[0] || '')) html += '<tr>'+cells.map((c)=>'<td>'+c+'</td>').join('')+'</tr>';
        continue;
      }
    }
    if (/^# /.test(t)) { html += '<h2>'+esc(t.slice(2))+'</h2>'; continue; }
    if (/^## /.test(t)) { html += '<h3>'+esc(t.slice(3))+'</h3>'; continue; }
    if (/^### /.test(t)) { html += '<h4>'+esc(t.slice(4))+'</h4>'; continue; }
    if (/^[-*] /.test(t)) { html += '<li>'+esc(t.slice(2))+'</li>'; continue; }
    if (t === '') { html += '<br/>'; continue; }
    html += '<p>'+esc(t).replace(/\\*\\*([^*]+)\\*\\*/g,'<strong>$1</strong>')+'</p>';
  }
  if (inCode) html += '</pre>';
  if (inTable) html += '</table>';
  return html;
}
</script>
</body>
</html>`;
  }
}
