// Runs repo Python scripts. Always execFile/spawn with an argument array: never a shell string.
import { execFile, spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, promises as fs } from "node:fs";
import path from "node:path";

import { OP_ID_PATTERN, PathError, codeRoot, repoPath, repoRoot } from "./paths";

export type ScriptResult = { code: number; stdout: string; stderr: string };

const SCRIPT_PATTERN = /^(scripts|eval|baseline)\/[a-z_]+\.py$/;

export function pythonBin(): string {
  const configured = process.env.PYTHON_BIN;
  if (configured && configured.trim()) {
    return path.isAbsolute(configured) ? configured : path.join(codeRoot(), configured);
  }
  const windows = process.platform === "win32";
  return path.join(codeRoot(), ".venv", windows ? "Scripts" : "bin", windows ? "python.exe" : "python");
}

/**
 * The interpreter for detached ops. On Windows a detached process has no console, so starting the
 * venv's python.exe (a console program that starts the real interpreter) opens a visible window.
 * pythonw.exe is the windowless twin; run_op.py then gives its own children a hidden console.
 */
function opPythonBin(): string {
  const python = pythonBin();
  if (process.platform !== "win32" || path.basename(python).toLowerCase() !== "python.exe") {
    return python;
  }
  const windowless = path.join(path.dirname(python), "pythonw.exe");
  return existsSync(windowless) ? windowless : python;
}

function scriptFile(script: string): string {
  if (!SCRIPT_PATTERN.test(script)) {
    throw new PathError(`not an allowed script: ${script}`);
  }
  return path.join(codeRoot(), script);
}

function scriptEnv(): NodeJS.ProcessEnv {
  return { ...process.env, REPO_ROOT: repoRoot(), PYTHONIOENCODING: "utf-8", PYTHONUTF8: "1" };
}

export function runScript(script: string, args: string[] = [], timeoutMs = 60_000): Promise<ScriptResult> {
  const file = scriptFile(script);
  return new Promise((resolve) => {
    execFile(/*turbopackIgnore: true*/
      pythonBin(),
      [file, ...args],
      { cwd: repoRoot(), env: scriptEnv(), timeout: timeoutMs, windowsHide: true, maxBuffer: 10 * 1024 * 1024 },
      (error, stdout, stderr) => {
        const code = error ? (typeof error.code === "number" ? error.code : 1) : 0;
        resolve({ code, stdout: String(stdout), stderr: String(stderr) || (error && !stderr ? error.message : "") });
      },
    );
  });
}

export async function runJson<T>(script: string, args: string[] = [], timeoutMs = 60_000): Promise<T> {
  const result = await runScript(script, args, timeoutMs);
  if (result.code !== 0) {
    throw new Error(result.stderr.trim() || `${script} exited ${result.code}`);
  }
  return JSON.parse(result.stdout) as T;
}

export type OpStatus = {
  id: string;
  script: string;
  status: "running" | "done" | "failed";
  output?: string[];
  result?: string | null;
  exit_code?: number | null;
};

/** Start a detached background op (scripts/run_op.py writes tmp/ops/<id>.json); returns its id. */
export async function startOp(script: string, args: string[] = [], resultFile?: string): Promise<string> {
  scriptFile(script);
  const id = randomBytes(8).toString("hex");
  const statusPath = repoPath("tmp", "ops", `${id}.json`);
  await fs.mkdir(path.dirname(statusPath), { recursive: true });
  const initial: OpStatus = { id, script, status: "running", result: resultFile ?? null };
  await fs.writeFile(statusPath, JSON.stringify(initial));

  const runner = path.join(codeRoot(), "scripts", "run_op.py");
  const runnerArgs = [runner, id, ...(resultFile ? ["--result", resultFile] : []), "--", script, ...args];
  const child = spawn(/*turbopackIgnore: true*/ opPythonBin(), runnerArgs, {
    cwd: repoRoot(),
    env: scriptEnv(),
    detached: true,
    stdio: "ignore",
    windowsHide: true,
  });
  child.unref();
  return id;
}

export async function readOp(id: string): Promise<OpStatus | null> {
  if (!OP_ID_PATTERN.test(id)) {
    throw new PathError("bad op id");
  }
  try {
    return JSON.parse(await fs.readFile(repoPath("tmp", "ops", `${id}.json`), "utf-8")) as OpStatus;
  } catch {
    return null;
  }
}
