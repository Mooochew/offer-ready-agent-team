import type { NextRequest } from "next/server";

import { jobExists, readDeliverable } from "@/lib/compare";
import { errorResponse, json } from "@/lib/http";
import { PathError, RUN_NAME_PATTERN, assertSlug } from "@/lib/paths";

export const dynamic = "force-dynamic";

/**
 * One deliverable of one run, as text: ?run=team|baseline-<backend>-<k>&path=outputs/writer/resume.md.
 * Only runs that exist and the fixed list of viewable deliverables are served, so no path traversal.
 */
export async function GET(request: NextRequest, context: RouteContext<"/api/compare/[slug]/file">) {
  try {
    const { slug } = await context.params;
    assertSlug(slug);
    const run = request.nextUrl.searchParams.get("run") ?? "";
    const relative = request.nextUrl.searchParams.get("path") ?? "";
    if (!RUN_NAME_PATTERN.test(run)) throw new PathError("unknown run");
    if (!(await jobExists(slug))) return json({ error: "no such job" }, 404);

    const text = await readDeliverable(slug, run, relative);
    if (text === null) return json({ error: "no such file" }, 404);
    return json({ run, path: relative, text });
  } catch (error) {
    return errorResponse(error);
  }
}
