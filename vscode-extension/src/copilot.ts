import * as vscode from 'vscode';
import { AgentRunner } from './agent';
import { SecretStore } from './secrets';

/**
 * GitHub Copilot / Chat integration.
 *
 * Two surfaces:
 *  1. `/optisql` slash command — a Chat participant. It grabs the selected SQL
 *     (or an argument) and runs the agent, then streams the report into chat.
 *  2. A language model tool `optisql_run` so Copilot's model can call the agent
 *     mid-conversation and fold the before/after report into its answer.
 */
export class Copilot {
  constructor(
    private readonly context: vscode.ExtensionContext,
    private readonly runner: AgentRunner
  ) {}

  register(): void {
    this.registerSlashCommand();
    this.registerTool();
  }

  /** `/optisql` slash command via the Chat participant API. */
  private registerSlashCommand(): void {
    const chat = (vscode as any).chat;
    if (!chat?.createChatParticipant) {
      return; // Chat API not available in this VS Code version.
    }

    const participant = chat.createChatParticipant(
      'optisql.tune',
      async (
        request: vscode.ChatRequest,
        context: vscode.ChatContext,
        responseStream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
      ) => {
        responseStream.progress('Looking for a SQL query to tune…');
        const query = await this.resolveQuery(request.prompt);
        if (token.isCancellationRequested) {
          return;
        }
        if (!query) {
          responseStream.markdown(
            "I couldn't find a SQL query. Select one in the editor, or mention a query like: " +
              '`SELECT * FROM orders WHERE customer_id = 12345;`'
          );
          return;
        }

        if (!(await SecretStore.load(this.context))) {
          responseStream.markdown(
            '**OptiSQL needs an Anthropic API key.**\n\nRun the `OptiSQL: Set Anthropic API key` command to add one, then try again.'
          );
          return;
        }

        responseStream.progress(
          'Running OptiSQL on the query… this may take a moment.'
        );
        try {
          const result = await this.runner.tune(query);
          responseStream.markdown(result.report);
        } catch (e) {
          responseStream.markdown(`**OptiSQL error:** ${e}`);
        }
      }
    );
    // Sticky participant: keep chat context but avoid noisy feedback handling.
    void participant;
  }

  /** Language model tool so Copilot's model can call OptiSQL mid-conversation. */
  private registerTool(): void {
    const lm = (vscode as any).languageModelTools;
    if (!lm?.registerTool) {
      return;
    }
    lm.registerTool(
      'optisql.run',
      {
        displayName: 'OptiSQL: Tune a SQL query',
        modelDescription:
          'Tune a slow SQL query with the OptiSQL agent. Run it when a user asks to optimize, speed up, diagnose, or explain a slow SQL SELECT query, or when they want a before/after performance benchmark. Input one SQL SELECT query.',
        inputSchema: {
          type: 'object',
          properties: {
            query: {
              type: 'string',
              description: 'The slow SQL SELECT query to tune.',
            },
          },
          required: ['query'],
        },
        tags: ['database', 'sql', 'performance'],
      },
      async (args: { query?: string } & Record<string, unknown>) => {
        const query = (args.query as string) ?? '';
        const key = await SecretStore.load(this.context);
        if (!key || !/[A-Za-z0-9]/.test(key)) {
          return JSON.stringify({
            error: 'No ANTHROPIC_API_KEY is set. Run "OptiSQL: Set Anthropic API key" first.',
          });
        }
        if (!query.trim()) {
          return JSON.stringify({ error: 'No query provided.' });
        }
        try {
          const result = await this.runner.tune(query);
          return JSON.stringify({ report: result.report });
        } catch (e) {
          return JSON.stringify({ error: `${e}` });
        }
      }
    );
  }

  /** Resolve the SQL to tune: explicit argument, editor selection, or query text in the prompt. */
  private async resolveQuery(prompt: string): Promise<string | undefined> {
    // Explicit SQL in the prompt (fences will clean very noisy text).
    const fence = /```(?:sql)?\s*\n([\s\S]*?)```/.exec(prompt);
    if (fence) {
      return fence[1].trim();
    }
    // Contains a SELECT ... raw statement?
    const stmt = /SELECT[\s\S]*?;/i.exec(prompt);
    if (stmt) {
      return stmt[0].trim();
    }
    // Fallback: editor selection.
    const editor = vscode.window.activeTextEditor;
    if (editor && !editor.selection.isEmpty) {
      return editor.document.getText(editor.selection).trim();
    }
    return undefined;
  }
}
