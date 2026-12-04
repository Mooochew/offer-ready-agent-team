import { promises as fs } from "node:fs";
import path from "node:path";
import type { NextRequest } from "next/server";

import { errorResponse, json } from "@/lib/http";
import { PathError, assertSlug, jobDir, resolveInside } from "@/lib/paths";

export const dynamic = "force-dynamic";

const CONTENT_TYPES: Record<string, string> = {
  ".md": "text/markdown; charset=utf-8",
  ".py": "text/x-python; charset=utf-8",
  ".txt": "text/plain; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
};

/** Download one file from inside a job folder. Nothing outside jobs/<slug>/ is reachable. */
export async function GET(request: NextRequest, context: RouteContext<"/api/jobs/[slug]/file">) {
  try {
    const { slug } = await context.params;
    const relative = request.nextUrl.searchParams.get("path") ?? "";
    if (!relative || relative.includes("\0")) throw new PathError("path is required");
    const root = jobDir(assertSlug(slug));
    const file = resolveInside(root, relative);

    const realRoot = await fs.realpath(root);
    const realFile = await fs.realpath(file).catch(() => null);
    if (!realFile || !(realFile === realRoot || realFile.startsWith(realRoot + path.sep))) {
      return json({ error: "no such file" }, 404);
    }
    const stat = await fs.stat(realFile);
    if (!stat.isFile()) return json({ error: "no such file" }, 404);

    const data = await fs.readFile(realFile);
    const extension = path.extname(realFile).toLowerCase();
    const inline = request.nextUrl.searchParams.get("inline") === "1";
    return new Response(new Uint8Array(data), {
      headers: {
        "Content-Type": CONTENT_TYPES[extension] ?? "application/octet-stream",
        "Content-Disposition": `${inline ? "inline" : "attachment"}; filename="${path.basename(realFile).replace(/"/g, "")}"`,
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch (error) {
    return errorResponse(error);
  }
}
