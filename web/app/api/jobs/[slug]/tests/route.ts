import type { NextRequest } from "next/server";

import { errorResponse, json } from "@/lib/http";
import { assertSlug } from "@/lib/paths";
import { runJson } from "@/lib/py";

export const dynamic = "force-dynamic";

/** Run each practice problem's pytest file (only when the Test results tab asks). */
export async function GET(_request: NextRequest, context: RouteContext<"/api/jobs/[slug]/tests">) {
  try {
    const { slug } = await context.params;
    return json(await runJson("scripts/run_prep_tests.py", [assertSlug(slug)], 600_000));
  } catch (error) {
    return errorResponse(error);
  }
}
