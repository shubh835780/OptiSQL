import * as vscode from 'vscode';

/**
 * Stores the Anthropic API key in VS Code's secret storage so it is never
 * written to disk in plaintext. Falls back to a root `.env` if present
 * (matching the CLI behavior) so users who already have a key keep working.
 */
export class SecretStore {
  private static readonly KEY = 'optisql.apiKey';

  static async load(context: vscode.ExtensionContext): Promise<string | undefined> {
    const stored = await context.secrets.get(SecretStore.KEY);
    if (stored && stored.trim()) {
      return stored.trim();
    }
    // Fallback: read a root .env if the user set one up for the CLI.
    return SecretStore.readEnvKey();
  }

  static async save(context: vscode.ExtensionContext, key: string): Promise<void> {
    await context.secrets.store(SecretStore.KEY, key.trim());
  }

  static async clear(context: vscode.ExtensionContext): Promise<void> {
    await context.secrets.delete(SecretStore.KEY);
  }

  private static readEnvKey(): string | undefined {
    const ws = vscode.workspace.workspaceFolders?.[0];
    if (!ws) {
      return undefined;
    }
    const envPath = vscode.Uri.joinPath(ws.uri, '.env');
    try {
      const buf = require('fs').readFileSync(envPath.fsPath, 'utf8');
      const m = /^\s*ANTHROPIC_API_KEY\s*=\s*(.+)\s*$/m.exec(buf);
      return m ? m[1].trim() : undefined;
    } catch {
      return undefined;
    }
  }
}
