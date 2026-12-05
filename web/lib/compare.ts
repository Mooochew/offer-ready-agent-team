// Reads a job's Compare data from eval_data/<slug>/ (docs/EVAL_FORMAT.md). Every file may be missing.
import { promises as fs } from "node:fs";
import path from "node:path";

import {
  type BaselineRunJson,
  type CompareData,
  type FileState,
  type JudgeFile,
  type Mapping,
  type Metrics,
  type Rubric,
  type Run,
  compareRunNames,
  VIEWABLE_FILES,
} from "./compareTypes";
import { readJobState, readRequest } from "./files";
import { PathError, RUN_NAME_PATTERN, evalDir, jobDir, resolveInside, runDir } from "./paths";

/** The eval files the page reads, by the name the API reports them under. */
export const EVAL_FILES = {
  metrics: "metrics.json",
  judgeOpenai: "judge-openai.json",
  judgeClaude: "judge-claude.json",
  rubric: "rubric.json",
  mapping: "judge-mapping.json",
  keywords: "keywords.json",
} as const;

async function readJson<T>(file: string): Promise<{ state: FileState; data: T | null }> {
  let raw: string;
  try {
    raw = await fs.readFile(file, "utf-8");
  } catch {
    return { state: "missing", data: null };
  }
  try {
    const data = JSON.parse(raw) as T;
    return data && typeof data === "object" ? { state: "ok", data } : { state: "invalid", data: null };
  } catch {
    return { state: "invalid", data: null };
  }
}

async function isDirectory(folder: string): Promise<boolean> {
  try {
    return (await fs.stat(folder)).isDirectory();
  } catch {
    return false;
  }
}

async function existingDeliverables(folder: string): Promise<string[]> {
  const found: string[] = [];
  for (const relative of VIEWABLE_FILES) {
    try {
      if ((await fs.stat(path.join(folder, relative))).isFile()) found.push(relative);
    } catch {
      // not written by this run
    }
  }
  return found;
}

export async function jobExists(slug: string): Promise<boolean> {
  return isDirectory(jobDir(slug));
}

export async function listRuns(slug: string): Promise<Run[]> {
  const runs: Run[] = [];
  const teamFolder = jobDir(slug);
  runs.push({
    name: "team",
    kind: "team",
    backend: null,
    number: null,
    folder: `jobs/${slug}`,
    deliverables: await existingDeliverables(teamFolder),
    runJson: null,
    runJsonState: null,
  });

  let names: string[] = [];
  try {
    names = await fs.readdir(evalDir(slug));
  } catch {
    names = [];
  }
  for (const name of names.sort(compareRunNames)) {
    const match = RUN_NAME_PATTERN.exec(name);
    if (!match || name === "team") continue;
    const folder = runDir(slug, name);
    if (!(await isDirectory(folder))) continue;
    const runJson = await readJson<BaselineRunJson>(path.join(folder, "run.json"));
    runs.push({
      name,
      kind: "baseline",
      backend: match[2],
      number: Number(match[3]),
      folder: `eval_data/${slug}/${name}`,
      deliverables: await existingDeliverables(folder),
      runJson: runJson.data,
      runJsonState: runJson.state,
    });
  }
  return runs;
}

function normalizeJudge(data: JudgeFile | null): JudgeFile | null {
  if (!data) return null;
  return { ...data, units: Array.isArray(data.units) ? data.units : [], summary: data.summary ?? {} };
}

export async function readCompare(slug: string): Promise<CompareData> {
  const folder = evalDir(slug);
  const read = <T>(name: string) => readJson<T>(path.join(folder, name));

  const [state, request, runs, metrics, judgeOpenai, judgeClaude, rubric, mapping, keywords] = await Promise.all([
    readJobState(slug).catch(() => ({}) as Record<string, unknown>),
    readRequest(slug).catch(() => ({}) as Record<string, unknown>),
    listRuns(slug),
    read<Metrics>(EVAL_FILES.metrics),
    read<JudgeFile>(EVAL_FILES.judgeOpenai),
    read<JudgeFile>(EVAL_FILES.judgeClaude),
    read<Rubric>(EVAL_FILES.rubric),
    read<Mapping>(EVAL_FILES.mapping),
    read<{ keywords: string[] }>(EVAL_FILES.keywords),
  ]);

  const files: Record<string, FileState> = {
    [EVAL_FILES.keywords]: keywords.state,
    [EVAL_FILES.metrics]: metrics.state,
    [EVAL_FILES.judgeOpenai]: judgeOpenai.state,
    [EVAL_FILES.judgeClaude]: judgeClaude.state,
    [EVAL_FILES.mapping]: mapping.state,
    [EVAL_FILES.rubric]: rubric.state,
  };
  for (const run of runs) {
    if (run.kind === "baseline") files[`${run.name}/run.json`] = run.runJsonState ?? "missing";
  }
  const missing = Object.entries(files)
    .filter(([, value]) => value !== "ok")
    .map(([name, value]) => (value === "invalid" ? `${name} (unreadable)` : name));

  const judges: CompareData["judges"] = {};
  const openai = normalizeJudge(judgeOpenai.data);
  const claude = normalizeJudge(judgeClaude.data);
  if (openai) judges.openai = openai;
  if (claude) judges.claude = claude;

  const metricsData = metrics.data ? { ...metrics.data, runs: metrics.data.runs ?? {} } : null;
  const rubricData = rubric.data
    ? { ...rubric.data, criteria: rubric.data.criteria ?? [], pairs: rubric.data.pairs ?? [], mean: rubric.data.mean ?? {} }
    : null;
  const mappingData = mapping.data ? { ...mapping.data, pairs: mapping.data.pairs ?? {} } : null;
  const field = (value: unknown) => (value === undefined || value === null ? null : String(value));

  return {
    slug,
    job: { status: field(state.status), company: field(request.company), role: field(request.role), mode: field(request.mode) },
    runs,
    files,
    missing,
    metrics: metricsData,
    judges,
    rubric: rubricData,
    mapping: mappingData,
  };
}

/** One deliverable's text for the viewer. Only known run names and the VIEWABLE_FILES list are reachable. */
export async function readDeliverable(slug: string, run: string, relative: string): Promise<string | null> {
  if (!(VIEWABLE_FILES as readonly string[]).includes(relative)) {
    throw new PathError("not a viewable deliverable");
  }
  const runs = await listRuns(slug);
  if (!runs.some((known) => known.name === run)) return null;
  const file = resolveInside(runDir(slug, run), relative);
  try {
    return await fs.readFile(file, "utf-8");
  } catch {
    return null;
  }
}
