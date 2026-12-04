import type { NextRequest } from "next/server";

import { errorResponse, json } from "@/lib/http";
import { assertSlug } from "@/lib/paths";
import { runScript } from "@/lib/py";

export const dynamic = "force-dynamic";

export async function POST(_request: NextRequest, context: RouteContext<"/api/jobs/[slug]/cancel">) {
  try {
    const { slug } = await context.params;
    const result = await runScript("scripts/cancel_job.py", [assertSlug(slug)]);
    if (result.code !== 0) return json({ error: result.stderr.trim() || "cancel failed" }, 400);
    return json({ ok: true, message: result.stdout.trim() });
  } catch (error) {
    return errorResponse(error);
  }
}
