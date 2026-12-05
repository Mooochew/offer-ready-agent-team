// Shapes the Compare route returns. The eval files themselves are specified in docs/EVAL_FORMAT.md;
// these types cover only the fields the page reads, and every one of them may be missing.

export type Verdict = "SUPPORTED" | "PARTIAL" | "NOT_SUPPORTED";
export const VERDICTS: Verdict[] = ["SUPPORTED", "PARTIAL", "NOT_SUPPORTED"];

/** A judge may also answer ERROR: no usable verdict after a retry (judge.py exits 1; a rerun retries it). */
export type JudgeVerdict = Verdict | "ERROR";

export type JudgeName = "openai" | "claude";
export const JUDGES: JudgeName[] = ["openai", "claude"];

export type FileState = "ok" | "missing" | "invalid";

export type CheckResult = { role?: string; check: string; ok: boolean; detail?: string };

export type BaselineRunJson = {
  slug?: string;
  backend?: string;
  run?: number;
  model?: string;
  finished_at?: string;
  duration_s?: number;
  prompt_sha256?: string;
  split?: { written?: string[]; missing?: string[]; unexpected?: string[] };
  validation?: { ok?: boolean; roles?: Record<string, { ok?: boolean; checks?: CheckResult[] }> };
};

export type Run = {
  name: string;
  kind: "team" | "baseline";
  backend: string | null;
  number: number | null;
  folder: string;
  deliverables: string[];
  runJson: BaselineRunJson | null;
  runJsonState: FileState | null;
};

export type Limit = { value: number | null; max?: number; expected?: number; ok: boolean } | null;

export type RunMetrics = {
  folder?: string;
  contract?: { ok: boolean; failed: string[] };
  citations?: { units: number; cited: number; unknown_ids: number; coverage: number };
  keywords?: { found: string[]; missing: string[]; coverage: number };
  limits?: Record<string, Limit | boolean | null> & { all_ok?: boolean };
  tests?: { problems: Record<string, { passed: number; failed: number; ok: boolean }>; pass_rate: number | null };
  process?: {
    tasks: number;
    revision_rounds: number;
    duration_s: number | null;
    reviews: { id: string; verdict: string; issues: number }[];
  } | null;
};

export type Metrics = { slug?: string; generated_at?: string; keywords?: string[]; runs: Record<string, RunMetrics> };

export type JudgeUnit = {
  id: string;
  run: string;
  file: string;
  n: number;
  text: string;
  cites: string[];
  verdict: JudgeVerdict;
  reason: string;
};

export type JudgeSummary = {
  units: number;
  supported: number;
  partial: number;
  not_supported: number;
  errors?: number;
  unsupported_rate: number;
};

export type JudgeFile = {
  judge?: string;
  model?: string;
  generated_at?: string;
  units: JudgeUnit[];
  summary: Record<string, JudgeSummary>;
};

export type Rubric = {
  model?: string;
  generated_at?: string;
  criteria: string[];
  pairs: { baseline: string; scores?: Record<string, Record<string, number>>; reason?: string }[];
  mean: Record<string, Record<string, number>>;
};

export type Mapping = { seed?: number; pairs: Record<string, { A: string; B: string }> };

/** A human-sample unit as the page sees it: an opaque key instead of the id, so the source stays hidden. */
export type HumanUnit = { key: string; text: string; facts: { id: string; text: string }[] };

export type Agreement = Partial<Record<JudgeName, { compared: number; agree: number; rate: number | null }>>;

export type HumanCheck = { saved_at?: string; answers: Record<string, Verdict>; agreement: Agreement | null };

export type CompareData = {
  slug: string;
  job: { status: string | null; company: string | null; role: string | null; mode: string | null };
  runs: Run[];
  files: Record<string, FileState>;
  missing: string[];
  metrics: Metrics | null;
  judges: Partial<Record<JudgeName, JudgeFile>>;
  rubric: Rubric | null;
  mapping: Mapping | null;
  humanSample: { seed: number | null; units: HumanUnit[] } | null;
  humanCheck: HumanCheck | null;
};

/** The deliverables the side-by-side viewer can open (run-relative). Writer files carry claim units. */
export const VIEWABLE_FILES = [
  "outputs/writer/resume.md",
  "outputs/writer/cover_letter.md",
  "outputs/writer/outreach.md",
  "outputs/writer/star_answers.md",
  "outputs/coach/questions.md",
  "outputs/coach/cheat_sheet.md",
] as const;

export function humanKey(index: number): string {
  return `u${String(index + 1).padStart(2, "0")}`;
}

/** A Compare run name: `team` or `baseline-<backend>-<k>` (docs/EVAL_FORMAT.md). */
export const RUN_NAME_PATTERN = /^(team|baseline-(openai|claude)-([1-9]\d{0,2}))$/;

/** Run order everywhere: `team`, then baselines sorted by backend (openai first) and number. */
export function compareRunNames(a: string, b: string): number {
  const key = (name: string): [number, number, number] => {
    const match = RUN_NAME_PATTERN.exec(name);
    if (!match || match[1] === "team") return [name === "team" ? 0 : 2, 0, 0];
    return [1, match[2] === "openai" ? 0 : 1, Number(match[3])];
  };
  const [left, right] = [key(a), key(b)];
  return left[0] - right[0] || left[1] - right[1] || left[2] - right[2] || a.localeCompare(b);
}
