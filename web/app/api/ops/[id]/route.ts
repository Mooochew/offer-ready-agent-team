import { promises as fs } from "node:fs";
import type { NextRequest } from "next/server";

import { errorResponse, json } from "@/lib/http";
import { resolveInside, repoRoot } from "@/lib/paths";
import { readOp } from "@/lib/py";

export const dynamic = "force-dynamic";

export async function GET(_request: NextRequest, context: RouteContext<"/api/ops/[id]">) {
  try {
    const { id } = await context.params;
    const op = await readOp(id);
    if (!op) return json({ error: "no such op" }, 404);
    let resultData: unknown = null;
    if (op.status === "done" && op.result) {
      try {
        resultData = JSON.parse(await fs.readFile(resolveInside(repoRoot(), op.result), "utf-8"));
      } catch {
        resultData = null;
      }
    }
    return json({ ...op, resultData });
  } catch (error) {
    return errorResponse(error);
  }
}
