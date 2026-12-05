// Reads a job's Compare data from eval_data/<slug>/ (docs/EVAL_FORMAT.md). Every file may be missing.
import { promises as fs } from "node:fs";
import path from "node:path";

import {
  type BaselineRunJson,
  type CompareData,
  type FileState,
  type HumanCheck,
  type HumanUnit,
  type JudgeFile,
  type Mapping,
  type Metrics,
  type Rubric,
  type Run,
  type Verdict,
  VERDICTS,
  compareRunNames,
  VIEWABLE_FILES,
  humanKey,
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
  humanSample: "human_sample.json",
  humanCheck: "human_check.json",
  keywords: "keywords.json",
} as const;

type RawSample = { seed?: number; units?: { id: string; text: string; facts?: { id: string; text: string }[] }[] };
type RawCheck = { saved_at?: string; answers?: Record<string, Verdict>; agreement?: HumanCheck["agreement"] };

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

/** The human sample with ids replaced by position keys (u01, u02, ...), so the page cannot tell the source. */
function hideSources(sample: RawSample | null): CompareData["humanSample"] {
  if (!sample) return null;
  const units: HumanUnit[] = (sample.units ?? []).map((unit, index) => ({
    key: humanKey(index),
    text: String(unit.text ?? ""),
    facts: Array.isArray(unit.facts) ? unit.facts.map((fact) => ({ id: String(fact.id), text: String(fact.text) })) : [],
  }));
  return { seed: typeof sample.seed === "number" ? sample.seed : null, units };
}

function answersByKey(sample: RawSample | null, check: RawCheck | null): HumanCheck | null {
  if (!check) return null;
  const keyOf = new Map((sample?.units ?? []).map((unit, index) => [unit.id, humanKey(index)]));
  const answers: Record<string, Verdict> = {};
  for (const [id, verdict] of Object.entries(check.answers ?? {})) {
    const key = keyOf.get(id);
    if (key) answers[key] = verdict;
  }
  return { saved_at: check.saved_at, answers, agreement: check.agreement ?? null };
}

export async function readCompare(slug: string): Promise<CompareData> {
  const folder = evalDir(slug);
  const read = <T>(name: string) => readJson<T>(path.join(folder, name));

  const [state, request, runs, metrics, judgeOpenai, judgeClaude, rubric, mapping, sample, check, keywords] = await Promise.all([
    readJobState(slug).catch(() => ({}) as Record<string, unknown>),
    readRequest(slug).catch(() => ({}) as Record<string, unknown>),
    listRuns(slug),
    read<Metrics>(EVAL_FILES.metrics),
    read<JudgeFile>(EVAL_FILES.judgeOpenai),
    read<JudgeFile>(EVAL_FILES.judgeClaude),
    read<Rubric>(EVAL_FILES.rubric),
    read<Mapping>(EVAL_FILES.mapping),
    read<RawSample>(EVAL_FILES.humanSample),
    read<RawCheck>(EVAL_FILES.humanCheck),
    read<{ keywords: string[] }>(EVAL_FILES.keywords),
  ]);

  const files: Record<string, FileState> = {
    [EVAL_FILES.keywords]: keywords.state,
    [EVAL_FILES.metrics]: metrics.state,
    [EVAL_FILES.judgeOpenai]: judgeOpenai.state,
    [EVAL_FILES.judgeClaude]: judgeClaude.state,
    [EVAL_FILES.mapping]: mapping.state,
    [EVAL_FILES.rubric]: rubric.state,
    [EVAL_FILES.humanSample]: sample.state,
    [EVAL_FILES.humanCheck]: check.state,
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
    humanSample: hideSources(sample.data),
    humanCheck: answersByKey(sample.data, check.data),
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

/**
 * Validate human-check answers and map them to real unit ids. Keys may be the unit id or its
 * position key (u01...); values must be a verdict. Throws PathError (400) on anything else.
 */
export async function resolveHumanAnswers(slug: string, answers: unknown): Promise<Record<string, Verdict>> {
  if (!answers || typeof answers !== "object" || Array.isArray(answers)) {
    throw new PathError("answers must be an object of unit -> verdict");
  }
  const sample = await readJson<RawSample>(path.join(/*turbopackIgnore: true*/ evalDir(slug), EVAL_FILES.humanSample));
  if (!sample.data) throw new PathError("there is no human_sample.json yet: run the sampler first");

  const units = sample.data.units ?? [];
  const idByKey = new Map<string, string>();
  units.forEach((unit, index) => {
    idByKey.set(unit.id, unit.id);
    idByKey.set(humanKey(index), unit.id);
  });

  const resolved: Record<string, Verdict> = {};
  for (const [key, value] of Object.entries(answers as Record<string, unknown>)) {
    const id = idByKey.get(key);
    if (!id) throw new PathError(`unknown unit: ${JSON.stringify(key).slice(0, 80)}`);
    if (typeof value !== "string" || !(VERDICTS as string[]).includes(value)) {
      throw new PathError(`answer for ${key} must be one of ${VERDICTS.join(", ")}`);
    }
    resolved[id] = value as Verdict;
  }
  if (!Object.keys(resolved).length) throw new PathError("no answers given");
  return resolved;
}

/** Same format as common.write_json: indent 2, UTF-8, trailing newline, atomic replace. */
export async function writeEvalJson(slug: string, name: string, data: unknown): Promise<void> {
  const file = resolveInside(evalDir(slug), name);
  await fs.mkdir(path.dirname(file), { recursive: true });
  const temp = `${file}.tmp`;
  await fs.writeFile(temp, JSON.stringify(data, null, 2) + "\n", "utf-8");
  await fs.rename(temp, file);
}

export function nowIso(): string {
  const now = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  return (
    `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}` +
    `T${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`
  );
}
