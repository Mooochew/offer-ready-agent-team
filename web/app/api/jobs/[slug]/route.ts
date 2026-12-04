import { promises as fs } from "node:fs";
import type { NextRequest } from "next/server";

import { listFiles, readGaps, readJobState, readLogTail, readRequest, readReviews, readTasks } from "@/lib/files";
import { errorResponse, json } from "@/lib/http";
import { assertSlug, jobDir } from "@/lib/paths";
import { teamStatus } from "@/lib/team";

export const dynamic = "force-dynamic";

export async function GET(_request: NextRequest, context: RouteContext<"/api/jobs/[slug]">) {
  try {
    const { slug } = await context.params;
    assertSlug(slug);
    try {
      await fs.access(jobDir(slug));
    } catch {
      return json({ error: "no such job" }, 404);
    }
    const tasks = await readTasks(slug);
    const [state, request, reviews, log, gaps, finalFiles, outputs, team] = await Promise.all([
      readJobState(slug),
      readRequest(slug),
      readReviews(slug, tasks),
      readLogTail(slug),
      readGaps(slug),
      listFiles(slug, "final"),
      listFiles(slug, "outputs"),
      teamStatus(),
    ]);
    const agents = Object.fromEntries(Object.entries(team.panes).map(([role, pane]) => [role, pane.status]));
    return json({ slug, state, request, tasks, reviews, log, gaps, final: finalFiles, outputs, agents });
  } catch (error) {
    return errorResponse(error);
  }
}
