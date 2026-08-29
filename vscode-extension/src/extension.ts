import * as vscode from 'vscode';
import * as path from 'path';
import { AgentRunner } from './agent';
import { PythonEnv } from './pythonEnv';
import { Panel } from './panel';
import { Copilot } from './copilot';
import { SecretStore } from './secrets';
import { Integrity } from './integrity';

let runner: AgentRunner | undefined;

export function activate(context: vscode.ExtensionContext): void {
  const env = new PythonEnv(context);
  runner = new AgentRunner(context, env);

  registerCommands(context, env, runner);
  registerTreeView(context, env, runner);

  new Copilot(context, runner).register();

  // Security layer: verify the bundled agent runtime is byte-for-byte what the
  // publisher signed. Detection only — the Open VSX namespace ownership claim
  // is the real prevention. See doc comments in integrity.ts.
  checkIntegrity(context);

  // Kick off a one-time env check so the "Set API key" need surfaces early.
  if (!process.env.ANTHROPIC_API_KEY) {
    void SecretStore.load(context).then((k) => {
      if (!k) {
        vscode.window
          .showInformationMessage(
            'OptiSQL: set your Anthropic API key to tune queries.',
            'Set key',
            'Open panel'
          )
          .then((choice) => {
            if (choice === 'Set key') {
              void setApiKeyCommand(context);
            } else if (choice === 'Open panel') {
              if (runner) {
                Panel.show(context, runner, env);
              }
            }
          });
      }
    });
  }
}

export function deactivate(): void {
  runner?.cancel();
}

// ---------------------------------------------------------------------------

/**
 * Verifies the bundled agent runtime against the publisher's signed manifest on
 * startup. On failure it surfaces a warning. An unsigned dev build is warned
 * but allowed to run; a definite tamper / impersonation is surfaced with a
 * stronger warning and the agent runner refuses to start the agent.
 */
function checkIntegrity(context: vscode.ExtensionContext): void {
  const agentDir = path.join(context.extensionPath, 'agent');
  const check = new Integrity(agentDir).verify();

  if (!check.ok) {
    const action = 'Show details';
    const message = check.unsigned
      ? 'OptiSQL: ⚠️ this build is unsigned (no publisher signature). It will ' +
        'run, but its origin isn\'t verified. Install from the Open VSX ' +
        'marketplace for a signed build.'
      : "OptiSQL: ⚠️ integrity check FAILED. This build does not match the " +
        "publisher's signature or was modified. It may be tampered with or " +
        'impersonating the extension.';
    void vscode.window
      .showWarningMessage(message, action)
      .then((choice) => {
        if (choice === action) {
          void vscode.window.showInformationMessage(
            'OptiSQL integrity details:\n\n' + check.detail,
            { modal: true }
          );
        }
      });
  }

  // Surface the check result in the agent layer so the runner can refuse to
  // run a definitively tampered or impersonated runtime.
  runner?.setIntegrityResult(check);
}

// ---------------------------------------------------------------------------

function registerCommands(
  context: vscode.ExtensionContext,
  env: PythonEnv,
  runner: AgentRunner
): void {
  context.subscriptions.push(
    vscode.commands.registerCommand('optisql.run', async () => {
      const query = await quickPickQuery(runner);
      if (!query) {
        return;
      }
      const panel = Panel.show(context, runner, env);
      await panel.runForPlugin(query);
    }),

    vscode.commands.registerCommand('optisql.openPanel', () => {
      Panel.show(context, runner, env);
    }),

    vscode.commands.registerCommand('optisql.generateDemoData', async () => {
      const py = await env.ensureInterpreter();
      if (!py) {
        vscode.window.showErrorMessage('OptiSQL: no Python interpreter found.');
        return;
      }
      const envPy = (await env.installDeps(extensionAgentDir(context))) ?? py;
      const script = vscode.Uri.joinPath(
        context.extensionUri,
        'agent',
        'make_data.py'
      ).fsPath;
      await vscode.window.withProgress(
        {
          location: vscode.ProgressLocation.Notification,
          title: 'OptiSQL: generating demo database…',
        },
        async () => {
          await runProcess(envPy, [script], env.storageDir);
        }
      );
      vscode.window.showInformationMessage('OptiSQL demo database ready.');
    }),

    vscode.commands.registerCommand('optisql.setApiKey', () =>
      setApiKeyCommand(context)
    )
  );
}

async function quickPickQuery(runner: AgentRunner): Promise<string | undefined> {
  const selected = vscode.window.activeTextEditor?.selection;
  let sel = '';
  if (selected && !selected.isEmpty) {
    sel = vscode.window.activeTextEditor!.document.getText(selected).trim();
  }
  if (sel) {
    return sel;
  }
  return vscode.window.showInputBox({
    prompt: 'Slow SQL query to tune',
    value: 'SELECT * FROM orders WHERE customer_id = 12345;',
    placeHolder: 'SELECT ...',
    validateInput: (v) => (v.trim() ? undefined : 'Enter a query'),
  });
}

async function setApiKeyCommand(context: vscode.ExtensionContext): Promise<void> {
  const key = await vscode.window.showInputBox({
    prompt: 'Anthropic API key (sk-ant-...)',
    password: true,
    ignoreFocusOut: true,
  });
  if (!key) {
    return;
  }
  await SecretStore.save(context, key);
  vscode.window.showInformationMessage('OptiSQL: API key saved.');
}

function extensionAgentDir(context: vscode.ExtensionContext): string {
  return require('path').join(context.extensionPath, 'agent');
}

function runProcess(
  py: string,
  args: string[],
  cwd: string
): Promise<void> {
  const { spawn } = require('child_process');
  return new Promise((resolve, reject) => {
    const child = spawn(py, args, { cwd });
    let out = '';
    child.stdout.on('data', (d: Buffer) => (out += d));
    child.stderr.on('data', (d: Buffer) => (out += d));
    child.on('close', (code: number) => {
      if (code === 0) {
        resolve();
      } else {
        reject(new Error(out || `exit ${code}`));
      }
    });
    child.on('error', reject);
  });
}

// ---------------------------------------------------------------------------

/** Minimal tree view listing example slow queries to make the activity bar useful. */
function registerTreeView(
  context: vscode.ExtensionContext,
  env: PythonEnv,
  runner: AgentRunner
): void {
  const provider = new ExampleTreeProvider();
  context.subscriptions.push(
    vscode.window.createTreeView('optisql.queries', {
      treeDataProvider: provider,
    })
  );
  const full = vscode.commands.registerCommand('optisql.openExample', (q: string) => {
    if (runner) {
      Panel.show(context, runner, env).runForPlugin(q);
    }
  });
  context.subscriptions.push(full);
}

class ExampleTreeProvider implements vscode.TreeDataProvider<{ label: string; query: string }> {
  private readonly items = [
    { label: 'Missing index on customer_id', query: 'SELECT * FROM orders WHERE customer_id = 12345;' },
    { label: 'Missing index on status', query: "SELECT COUNT(*) FROM orders WHERE status = 'pending';" },
    { label: 'Function on column', query: "SELECT * FROM orders WHERE order_date >= '2024-01-01';" },
    { label: 'Join without indexes', query: 'SELECT c.name, SUM(oi.quantity) FROM customers c JOIN orders o ON o.customer_id = c.id JOIN order_items oi ON oi.order_id = o.id WHERE c.country = \'US\' GROUP BY c.name;' },
  ];

  getTreeItem(el: { label: string; query: string }): vscode.TreeItem {
    const item = new vscode.TreeItem(el.label, vscode.TreeItemCollapsibleState.None);
    item.description = el.query;
    item.command = {
      command: 'optisql.openExample',
      title: 'Open',
      arguments: [el.query],
    };
    item.iconPath = new vscode.ThemeIcon('zap');
    return item;
  }

  getChildren(): { label: string; query: string }[] {
    return this.items;
  }
}
