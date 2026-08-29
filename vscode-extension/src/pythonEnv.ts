import * as vscode from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import { spawn } from 'child_process';

/**
 * First-run environment bootstrap.
 *
 * We can't ship a full CPython inside the .vsix, so the extension depends on
 * the Python extension, finds an interpreter, and creates an isolated venv
 * inside its own `globalStorage`. The `pip install` runs exactly once, guarded
 * by a marker file. The result: the user never types a pip command.
 */
export class PythonEnv {
  private static readonly MARKER = '.optisql-venv-installed';
  private initialized = false;

  constructor(private readonly context: vscode.ExtensionContext) {}

  /** Extension's own storage dir where the venv + demo DB live. */
  get storageDir(): string {
    return this.context.globalStorageUri.fsPath;
  }

  /**
   * Resolve the bundled agent's Python interpreter, provisioning the venv if
   * needed. Returns undefined if no interpreter could be found.
   */
  async ensureInterpreter(): Promise<string | undefined> {
    const api = await this.pythonApi();
    if (!api) {
      vscode.window.showErrorMessage(
        'OptiSQL requires the Microsoft Python extension. Please install it to continue.'
      );
      return undefined;
    }

    const envs = api.environments;
    const active = envs.getActiveEnvironmentPath();
    if (!active || !active.path) {
      // Ask the user to pick one with the standard Python command.
      await vscode.commands.executeCommand('python.selectInterpreter');
      const retry = envs.getActiveEnvironmentPath();
      if (!retry || !retry.path) {
        vscode.window.showErrorMessage(
          'OptiSQL could not find a Python interpreter. Select one with the "Python: Select Interpreter" command and try again.'
        );
        return undefined;
      }
    }

    const pyPath = active.path;
    this.initialized =
      fs.existsSync(path.join(this.storageDir, PythonEnv.MARKER)) &&
      fs.existsSync(this.venvPython(pyPath));

    return pyPath;
  }

  /** Run the one-time `pip install` into the extension's venv (guarded). */
  async installDeps(agentDir: string): Promise<string | undefined> {
    const api = await this.pythonApi();
    if (!api) {
      return undefined;
    }
    const envs = api.environments;
    const active = envs.getActiveEnvironmentPath();
    if (!active || !active.path) {
      return undefined;
    }

    const marker = path.join(this.storageDir, PythonEnv.MARKER);
    if (fs.existsSync(marker)) {
      return undefined; // already done
    }

    const venvPath = path.join(this.storageDir, 'venv');
    const pyexe = this.venvPython(active.path);
    const reqFile = path.join(agentDir, 'requirements.txt');
    if (!fs.existsSync(reqFile)) {
      vscode.window.showWarningMessage(
        `OptiSQL: ${reqFile} not found. Agent deps may be missing.`
      );
      return undefined;
    }

    await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: 'OptiSQL: setting up Python environment (first run only)…',
        cancellable: false,
      },
      async (progress) => {
        progress.report({ message: 'creating venv' });
        await this.run(path.dirname(pyexe), [
          pyexe,
          '-m',
          'venv',
          venvPath,
        ]);

        const venvPy = this.venvPython(venvPath);
        progress.report({ message: 'installing dependencies' });
        await this.run(venvPath, [venvPy, '-m', 'pip', 'install', '--quiet', '--upgrade', 'pip']);
        await this.run(venvPath, [
          venvPy,
          '-m',
          'pip',
          'install',
          '--quiet',
          '--upgrade',
          '-r',
          reqFile,
        ]);
      }
    );

    fs.writeFileSync(marker, String(Date.now()));
    return this.venvPython(venvPath);
  }

  /** Return the python executable name for a given platform/interpreter. */
  private venvPython(base: string): string {
    // If base is itself a python.exe path, return it directly on Windows.
    if (process.platform === 'win32') {
      if (/python.*\.exe$/i.test(base)) {
        return base;
      }
      return path.join(base, 'Scripts', 'python.exe');
    }
    return path.join(base, 'bin', 'python');
  }

  private async pythonApi(): Promise<import('@vscode/python-extension').PythonExtension | undefined> {
    try {
      const mod = await import('@vscode/python-extension');
      return mod.PythonExtension.api();
    } catch {
      return undefined;
    }
  }

  private run(cwd: string, args: string[]): Promise<void> {
    return new Promise((resolve, reject) => {
      let out = '';
      const child = spawn(args[0], args.slice(1), {
        cwd,
        shell: process.platform === 'win32',
      });
      child.stdout?.on('data', (d) => (out += d.toString()));
      child.stderr?.on('data', (d) => (out += d.toString()));
      child.on('error', reject);
      child.on('close', (code) => {
        if (code === 0) {
          resolve();
        } else {
          reject(new Error(out || `process exited with code ${code}`));
        }
      });
    });
  }
}
