import { randomBytes } from "node:crypto";
import { promises as fs } from "node:fs";
import path from "node:path";

import { errorResponse, json, readJsonBody, text } from "@/lib/http";
import { PathError, repoPath } from "@/lib/paths";
import { startOp } from "@/lib/py";

export const dynamic = "force-dynamic";

/** Draft keywords from posting text as a background op; poll /api/ops/<id> for resultData. */
export async function POST(request: Request) {
  try {
    const body = await readJsonBody(request);
    const posting = text(body.posting, "posting");
    if (!posting.trim()) throw new PathError("paste the posting first");

    const id = randomBytes(6).toString("hex");
    const postingFile = repoPath("tmp", "keywords", `${id}-posting.md`);
    const resultRelative = `tmp/keywords/${id}.json`;
    await fs.mkdir(path.dirname(postingFile), { recursive: true });
    await fs.writeFile(postingFile, posting, "utf-8");

    const op = await startOp("eval/draft_keywords.py", ["--posting", postingFile, "--out", repoPath(resultRelative)], resultRelative);
    return json({ op });
  } catch (error) {
    return errorResponse(error);
  }
}
