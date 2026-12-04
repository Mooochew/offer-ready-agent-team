import { randomBytes } from "node:crypto";
import { promises as fs } from "node:fs";
import path from "node:path";

import { readFileText } from "@/lib/files";
import { errorResponse, json, readJsonBody, text } from "@/lib/http";
import { FACT_ID_PATTERN, PathError, profileDir, repoPath } from "@/lib/paths";
import { runScript, startOp } from "@/lib/py";

export const dynamic = "force-dynamic";

const UPLOAD_TYPES = new Set([".pdf", ".docx", ".md", ".txt"]);
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

async function approval() {
  const result = await runScript("scripts/approve_profile.py", ["--check"]);
  return { approved: result.code === 0, reason: result.stdout.trim() || result.stderr.trim() };
}

export async function GET() {
  try {
    const bankText = await readFileText(path.join(profileDir(), "fact_bank.json"));
    let uploads: string[] = [];
    try {
      uploads = (await fs.readdir(path.join(profileDir(), "uploads"))).sort();
    } catch {
      uploads = [];
    }
    return json({
      resume: await readFileText(path.join(profileDir(), "resume.md")),
      bank: bankText ? JSON.parse(bankText) : null,
      approval: await approval(),
      uploads,
    });
  } catch (error) {
    return errorResponse(error);
  }
}

function factId(value: unknown): string {
  const id = text(value, "id", 10).toUpperCase();
  if (!FACT_ID_PATTERN.test(id)) throw new PathError("bad fact id");
  return id;
}

function scriptReply(result: { code: number; stdout: string; stderr: string }) {
  const message = (result.code === 0 ? result.stdout : result.stderr || result.stdout).trim();
  return json({ ok: result.code === 0, message }, result.code === 0 ? 200 : 400);
}

async function handleUpload(request: Request) {
  const form = await request.formData();
  const file = form.get("file");
  if (!(file instanceof File)) throw new PathError("no file uploaded");
  const extension = path.extname(file.name).toLowerCase();
  if (!UPLOAD_TYPES.has(extension)) throw new PathError("upload a PDF, DOCX, MD or TXT file");
  if (file.size > MAX_UPLOAD_BYTES) throw new PathError("file is larger than 10 MB");

  const safeName = path.basename(file.name).replace(/[^A-Za-z0-9._-]/g, "_");
  const uploads = path.join(profileDir(), "uploads");
  await fs.mkdir(uploads, { recursive: true });
  const target = path.join(uploads, safeName);
  await fs.writeFile(target, Buffer.from(await file.arrayBuffer()));
  return scriptReply(await runScript("scripts/parse_resume.py", [target]));
}

export async function POST(request: Request) {
  try {
    if ((request.headers.get("content-type") ?? "").startsWith("multipart/form-data")) {
      return await handleUpload(request);
    }

    const body = await readJsonBody(request);
    switch (body.action) {
      case "paste": {
        const pasted = text(body.text, "text");
        const file = repoPath("tmp", `paste-${randomBytes(6).toString("hex")}.txt`);
        await fs.mkdir(path.dirname(file), { recursive: true });
        await fs.writeFile(file, pasted, "utf-8");
        const result = await runScript("scripts/parse_resume.py", ["--text", file]);
        await fs.rm(file, { force: true });
        return scriptReply(result);
      }
      case "draft": {
        const op = await startOp("scripts/draft_facts.py", body.force === true ? ["--force"] : []);
        return json({ op });
      }
      case "add":
        return scriptReply(await runScript("scripts/facts.py", ["add", "--", text(body.text, "text", 2000)]));
      case "edit":
        return scriptReply(await runScript("scripts/facts.py", ["edit", factId(body.id), "--", text(body.text, "text", 2000)]));
      case "delete":
        return scriptReply(await runScript("scripts/facts.py", ["delete", factId(body.id)]));
      case "accept":
        return scriptReply(await runScript("scripts/facts.py", ["accept", factId(body.id)]));
      case "render":
        return scriptReply(await runScript("scripts/facts.py", ["render"]));
      case "approve":
        return scriptReply(await runScript("scripts/approve_profile.py"));
      default:
        throw new PathError("unknown action");
    }
  } catch (error) {
    return errorResponse(error);
  }
}
