import { randomBytes } from "node:crypto";
import { promises as fs } from "node:fs";
import path from "node:path";

import { listJobs, readActive } from "@/lib/files";
import { errorResponse, json, readJsonBody, text } from "@/lib/http";
import { PathError, repoPath } from "@/lib/paths";
import { runScript } from "@/lib/py";
import { teamStatus } from "@/lib/team";

export const dynamic = "force-dynamic";

async function startConditions() {
  const [approvalResult, team, active] = await Promise.all([
    runScript("scripts/approve_profile.py", ["--check"]),
    teamStatus(),
    readActive(),
  ]);
  const reasons: string[] = [];
  if (approvalResult.code !== 0) reasons.push(`Profile: ${approvalResult.stdout.trim() || "not approved"}`);
  if (!team.online) reasons.push(`Team offline: ${team.reason || "launch it with launch.py"}`);
  if (active) reasons.push(`Job ${active} is active: wait for it or cancel it`);
  return { canStart: reasons.length === 0, reasons, active, team };
}

export async function GET() {
  try {
    const [jobs, conditions] = await Promise.all([listJobs(), startConditions()]);
    return json({ jobs, ...conditions });
  } catch (error) {
    return errorResponse(error);
  }
}

export async function POST(request: Request) {
  try {
    const body = await readJsonBody(request);
    const posting = text(body.posting, "posting");
    if (!posting.trim()) throw new PathError("paste the posting first");
    const mode = body.mode === "short" ? "short" : "full";
    const keywords = Array.isArray(body.keywords) ? body.keywords.map((keyword) => text(keyword, "keyword", 200).trim()).filter(Boolean) : [];
    if (mode === "full" && keywords.length === 0) throw new PathError("full mode needs keywords: draft them, then edit");

    const conditions = await startConditions();
    if (!conditions.canStart) return json({ error: conditions.reasons.join("; ") }, 409);

    const folder = repoPath("tmp", "submit", randomBytes(6).toString("hex"));
    await fs.mkdir(folder, { recursive: true });
    const postingFile = path.join(folder, "posting.md");
    await fs.writeFile(postingFile, posting, "utf-8");
    const args = ["--posting", postingFile, "--mode", mode, "--origin", "ui"];

    if (keywords.length) {
      const keywordsFile = path.join(folder, "keywords.json");
      await fs.writeFile(keywordsFile, JSON.stringify({ keywords }, null, 2), "utf-8");
      args.push("--keywords", keywordsFile);
    }
    const notes = typeof body.notes === "string" ? text(body.notes, "notes") : "";
    if (notes.trim()) {
      const notesFile = path.join(folder, "notes.md");
      await fs.writeFile(notesFile, notes, "utf-8");
      args.push("--notes", notesFile);
    }
    for (const field of ["url", "company", "role"] as const) {
      const value = typeof body[field] === "string" ? text(body[field], field, 500).trim() : "";
      if (value) args.push(`--${field}`, value);
    }

    const result = await runScript("scripts/submit_job.py", args, 240_000);
    const lines = result.stdout.trim().split(/\r?\n/);
    const slug = lines.find((line) => line.startsWith("created jobs/"))?.slice("created jobs/".length) ?? null;
    if (result.code !== 0) {
      return json({ error: result.stderr.trim() || "submit failed", slug }, slug ? 502 : 409);
    }
    return json({ slug });
  } catch (error) {
    return errorResponse(error);
  }
}
