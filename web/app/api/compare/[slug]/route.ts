import { promises as fs } from "node:fs";
import type { NextRequest } from "next/server";

import { EVAL_FILES, jobExists, nowIso, readCompare, resolveHumanAnswers, writeEvalJson } from "@/lib/compare";
import { errorResponse, json, readJsonBody } from "@/lib/http";
import { PathError, assertSlug, evalDir, resolveInside } from "@/lib/paths";
import { runScript, startOp } from "@/lib/py";

export const dynamic = "force-dynamic";

const BACKENDS = ["openai", "claude"];
const MAX_BASELINE_RUNS = 5;

/** Everything the Compare page shows, in one JSON. Missing eval files are listed in `missing`. */
export async function GET(_request: NextRequest, context: RouteContext<"/api/compare/[slug]">) {
  try {
    const { slug } = await context.params;
    assertSlug(slug);
    if (!(await jobExists(slug))) return json({ error: "no such job" }, 404);
    return json(await readCompare(slug));
  } catch (error) {
    return errorResponse(error);
  }
}

async function exists(file: string): Promise<boolean> {
  try {
    await fs.access(file);
    return true;
  } catch {
    return false;
  }
}

async function startBaseline(slug: string, body: Record<string, unknown>): Promise<Response> {
  const backend = body.backend;
  if (typeof backend !== "string" || !BACKENDS.includes(backend)) {
    throw new PathError(`backend must be one of ${BACKENDS.join(", ")}`);
  }
  const n = body.n === undefined ? 2 : body.n;
  if (typeof n !== "number" || !Number.isInteger(n) || n < 1 || n > MAX_BASELINE_RUNS) {
    throw new PathError(`n must be a whole number from 1 to ${MAX_BASELINE_RUNS}`);
  }

  // run_baseline.py refuses to overwrite a run folder; say so now instead of in a failed op.
  for (let k = 1; k <= n; k++) {
    if (await exists(resolveInside(evalDir(slug), `baseline-${backend}-${k}`))) {
      return json({ error: `baseline-${backend}-${k} already exists; runs are never overwritten` }, 409);
    }
  }
  const op = await startOp("baseline/run_baseline.py", ["--job", slug, "--backend", backend, "--n", String(n)]);
  return json({ op });
}

async function saveHumanCheck(slug: string, body: Record<string, unknown>): Promise<Response> {
  const answers = await resolveHumanAnswers(slug, body.answers);
  await writeEvalJson(slug, EVAL_FILES.humanCheck, { saved_at: nowIso(), answers, agreement: null });

  const result = await runScript("eval/sample_claims.py", ["--job", slug, "--agreement"], 120_000);
  const data = await readCompare(slug);
  if (result.code !== 0) {
    const detail = (result.stderr || result.stdout).trim().split("\n").slice(-3).join(" ");
    return json({ ok: true, saved: Object.keys(answers).length, agreementError: detail || `exit ${result.code}`, humanCheck: data.humanCheck });
  }
  return json({ ok: true, saved: Object.keys(answers).length, humanCheck: data.humanCheck });
}

/**
 * Actions: baseline {backend, n}, evaluate, judge, sample (background ops; returns {op}),
 * human_check {answers} (saves human_check.json, then computes agreement with each judge).
 */
export async function POST(request: NextRequest, context: RouteContext<"/api/compare/[slug]">) {
  try {
    const { slug } = await context.params;
    assertSlug(slug);
    const body = await readJsonBody(request);
    if (!(await jobExists(slug))) return json({ error: "no such job" }, 404);

    switch (body.action) {
      case "baseline":
        return await startBaseline(slug, body);
      case "evaluate":
        return json({ op: await startOp("eval/evaluate.py", ["--job", slug]) });
      case "judge":
        return json({ op: await startOp("eval/judge.py", ["--job", slug]) });
      case "sample":
        return json({ op: await startOp("eval/sample_claims.py", ["--job", slug]) });
      case "human_check":
        return await saveHumanCheck(slug, body);
      default:
        throw new PathError("action must be baseline, evaluate, judge, sample or human_check");
    }
  } catch (error) {
    return errorResponse(error);
  }
}
