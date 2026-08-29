import * as vscode from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import { spawn, ChildProcess } from 'child_process';
import { SecretStore } from './secrets';
import { PythonEnv } from './pythonEnv';
import { IntegrityResult } from './integrity';

export interface AgentRun {
  /** Final markdown report from the agent. */
  report: string;
  /** Raw captured stdout (diagnostic logs + report). */
  raw: string;
}

/**
 * Runs the bundled Python agent against a SQL query and returns the report.
 * Streams progress to an onDidUpdate callback so the panel can show it live.
 */
export class AgentRunner {
  private current: ChildProcess | undefined;
  private readonly agentDir: string;
  private integrity: IntegrityResult | undefined;

  constructor(
    private readonly context: vscode.ExtensionContext,
    private readonly env: PythonEnv
  ) {
    this.agentDir = path.join(context.extensionPath, 'agent');
  }

  get isRunning(): boolean {
    return !!this.current;
  }

  /**
   * The integrity check runs once on activation. A manifest that is present but
   * FAILS its signature or file comparison is a definite tamper / impersonation
   * — the agent refuses to run. An unsigned (no manifest) build is treated as a
   * dev build: allowed, but surfaced to the user as a warning.
   */
  setIntegrityResult(result: IntegrityResult): void {
    this.integrity = result;
  }

  async tune(
    query: string,
    onUpdate?: (chunk: string) => void,
    backend: 'direct' | 'langchain' = 'direct'
  ): Promise<AgentRun> {
    if (this.current) {
      throw new Error('OptiSQL is already running a query.');
    }

    // Security gate: block on a definite tamper / impersonation (manifest
    // present but failing). An unsigned dev build is allowed (warned upstream).
    if (this.integrity && !this.integrity.ok && !this.integrity.unsigned) {
      throw new Error(
        "OptiSQL will not run: this build failed the publisher's integrity " +
          'check. It may have been tampered with or impersonated. ' +
          (this.integrity.detail || '')
      );
    }

    const key = await SecretStore.load(this.context);
    if (!key) {
      throw new Error(
        'No Anthropic API key set. Run "OptiSQL: Set Anthropic API key" first.'
      );
    }

    // Provision the venv on first run.
    let py = await this.env.ensureInterpreter();
    if (!py) {
      throw new Error('No Python interpreter available.');
    }
    py = (await this.env.installDeps(this.agentDir)) ?? py;

    const script = backend === 'langchain' ? 'agent_langchain.py' : 'agent.py';
    const scriptPath = path.join(this.agentDir, script);
    if (!fs.existsSync(scriptPath)) {
      throw new Error(`Backend '${backend}' is not available in this build.`);
    }

    const dbPath = path.join(this.env.storageDir, 'shop.db');
    const copyPath = path.join(this.env.storageDir, 'shop_copy.db');

    return new Promise<AgentRun>((resolve, reject) => {
      let raw = '';
      const child = spawn(py, [scriptPath, query], {
        cwd: this.agentDir,
        env: {
          ...process.env,
          ANTHROPIC_API_KEY: key,
          OPTISQL_DB_PATH: dbPath,
          OPTISQL_COPY_PATH: copyPath,
        },
      });

      this.current = child;

      const stream = (data: Buffer) => {
        const s = data.toString();
        raw += s;
        onUpdate?.(s);
      };
      child.stdout?.on('data', stream);
      child.stderr?.on('data', stream);

      child.on('error', (err) => {
        this.current = undefined;
        reject(err);
      });

      child.on('close', (code) => {
        this.current = undefined;
        if (code === 0) {
          // The report is the last non-empty chunk; prefer stdout minus the
          // tool-call logs already shown via stderr.
          resolve({ report: extractReport(raw), raw });
        } else {
          reject(new Error(`Agent exited with code ${code}.\n${raw}`));
        }
      });
    });
  }

  cancel(): void {
    if (this.current) {
      this.current.kill();
      this.current = undefined;
    }
  }
}

function extractReport(raw: string): string {
  // The CLI prints tool-call progress to stderr; the report is on stdout.
  // Simple heuristic: take the last block of consecutive non-empty lines.
  const lines = raw.split(/\r?\n/).map((l) => l.trimEnd());
  let start = lines.length;
  while (start > 0 && (lines[start - 1].trim() === '')) {
    start--;
  }
  const block = lines.slice(0, start).join('\n').trim();
  return block || raw.trim() || 'The agent produced no report.';
}
