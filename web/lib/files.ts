// Reads job folders: task front matter, review verdicts and issues, log.md, request.md, gaps, outputs.
import { promises as fs } from "node:fs";
import path from "node:path";
import YAML from "yaml";

import { isValidSlug, jobDir, repoPath } from "./paths";

export type Task = {
  id: string;
  role: string;
  title: string;
  status: string;
  round: number;
  depends_on: string[];
  review_by: string | null;
  created: string | null;
  started: string | null;
  finished: string | null;
};

export type Review = {
  id: string;
  file: string;
  round: number;
  reviews: string;
  verdict: "PASS" | "REVISE" | null;
  issues: string[];
  revisionTask: string | null;
};

export type JobSummary = {
  slug: string;
  status: string;
  mode: string;
  company: string;
  role: string;
  created: string | null;
  finished: string | null;
  rounds: number;
};

const TASK_FILE = /^(T0[1-5](?:r[2-9])?)-[a-z_]+\.md$/;
const REVIEW_FILE = /^R-(T0[45](?:r[2-9])?)\.md$/;
const VERDICT = /^\s*\**verdict\**\s*:\s*\**\s*(PASS|REVISE)\b/i;
const ISSUE = /^\s*(\d+)[.)]\s+(.*\S)/;

async function readText(file: string): Promise<string | null> {
  try {
    return await fs.readFile(file, "utf-8");
  } catch {
    return null;
  }
}

export function parseFrontMatter(text: string): { data: Record<string, unknown>; body: string } {
  const normalized = text.replace(/\r\n/g, "\n");
  if (!normalized.startsWith("---")) return { data: {}, body: normalized };
  const end = normalized.indexOf("\n---", 3);
  if (end < 0) return { data: {}, body: normalized };
  const data = (YAML.parse(normalized.slice(3, end)) ?? {}) as Record<string, unknown>;
  const body = normalized.slice(end + 4).replace(/^\n/, "");
  return { data, body };
}

function roundOf(taskId: string): number {
  const match = /r(\d)$/.exec(taskId);
  return match ? Number(match[1]) : 1;
}

function sortKey(taskId: string): number {
  return roundOf(taskId) * 10 + Number(taskId.slice(1, 3));
}

export async function readTasks(slug: string): Promise<Task[]> {
  const folder = path.join(jobDir(slug), "tasks");
  let names: string[] = [];
  try {
    names = await fs.readdir(folder);
  } catch {
    return [];
  }
  const tasks: Task[] = [];
  for (const name of names) {
    if (!TASK_FILE.test(name)) continue;
    const text = await readText(path.join(folder, name));
    if (!text) continue;
    const { data } = parseFrontMatter(text);
    const id = String(data.id ?? name.split("-")[0]);
    tasks.push({
      id,
      role: String(data.role ?? ""),
      title: String(data.title ?? ""),
      status: String(data.status ?? "todo"),
      round: Number(data.round ?? roundOf(id)),
      depends_on: Array.isArray(data.depends_on) ? data.depends_on.map(String) : [],
      review_by: data.review_by ? String(data.review_by) : null,
      created: data.created ? String(data.created) : null,
      started: data.started ? String(data.started) : null,
      finished: data.finished ? String(data.finished) : null,
    });
  }
  return tasks.sort((a, b) => sortKey(a.id) - sortKey(b.id));
}

export function parseReview(text: string): { verdict: Review["verdict"]; issues: string[] } {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  let verdict: Review["verdict"] = null;
  let verdictIndex = -1;
  lines.forEach((line, index) => {
    const match = VERDICT.exec(line);
    if (match) {
      verdict = match[1].toUpperCase() as Review["verdict"];
      verdictIndex = index;
    }
  });
  if (verdictIndex < 0) return { verdict: null, issues: [] };
  const issues: string[] = [];
  for (const line of lines.slice(verdictIndex + 1)) {
    const match = ISSUE.exec(line);
    if (match) issues.push(match[2].trim());
    else if (issues.length && line.trim() && !line.trim().startsWith("#") && !line.trim().startsWith("<!--")) {
      issues[issues.length - 1] += " " + line.trim();
    }
  }
  return { verdict, issues };
}

export async function readReviews(slug: string, tasks: Task[]): Promise<Review[]> {
  const folder = path.join(jobDir(slug), "reviews");
  let names: string[] = [];
  try {
    names = await fs.readdir(folder);
  } catch {
    return [];
  }
  const taskIds = new Set(tasks.map((task) => task.id));
  const reviews: Review[] = [];
  for (const name of names) {
    const match = REVIEW_FILE.exec(name);
    if (!match) continue;
    const id = match[1];
    const round = roundOf(id);
    const authorBase = id.startsWith("T04") ? "T02" : "T03";
    const reviews_ = round === 1 ? authorBase : `${authorBase}r${round}`;
    const nextRevision = `${authorBase}r${round + 1}`;
    const text = (await readText(path.join(folder, name))) ?? "";
    const parsed = parseReview(text);
    reviews.push({
      id,
      file: `reviews/${name}`,
      round,
      reviews: reviews_,
      verdict: parsed.verdict,
      issues: parsed.issues,
      revisionTask: taskIds.has(nextRevision) ? nextRevision : null,
    });
  }
  return reviews.sort((a, b) => sortKey(a.id) - sortKey(b.id));
}

export async function readLogTail(slug: string, lines = 200): Promise<string[]> {
  const text = await readText(path.join(jobDir(slug), "log.md"));
  if (!text) return [];
  return text.replace(/\r\n/g, "\n").trim().split("\n").slice(-lines);
}

export async function readRequest(slug: string): Promise<Record<string, unknown>> {
  const text = await readText(path.join(jobDir(slug), "request.md"));
  return text ? parseFrontMatter(text).data : {};
}

export async function readJobState(slug: string): Promise<Record<string, unknown>> {
  const text = await readText(path.join(jobDir(slug), "job.json"));
  return text ? (JSON.parse(text) as Record<string, unknown>) : {};
}

export async function readGaps(slug: string): Promise<string[]> {
  const gaps: string[] = [];
  for (const role of ["analyst", "writer", "coach"]) {
    const text = await readText(path.join(jobDir(slug), "outputs", role, "changelog.md"));
    if (!text) continue;
    for (const line of text.split(/\r?\n/)) {
      if (/\bGAP\b/i.test(line)) gaps.push(`${role}: ${line.replace(/^[-*\s]+/, "").trim()}`);
    }
  }
  return gaps;
}

/** Files under a job subfolder, as job-relative paths with forward slashes. */
export async function listFiles(slug: string, subfolder: string): Promise<string[]> {
  const root = jobDir(slug);
  const start = path.join(root, subfolder);
  const found: string[] = [];
  async function walk(folder: string) {
    let entries: import("node:fs").Dirent[] = [];
    try {
      entries = await fs.readdir(folder, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (entry.name === "__pycache__" || entry.name.startsWith(".")) continue;
      const full = path.join(folder, entry.name);
      if (entry.isDirectory()) await walk(full);
      else found.push(path.relative(root, full).split(path.sep).join("/"));
    }
  }
  await walk(start);
  return found.sort();
}

export async function readActive(): Promise<string | null> {
  const text = await readText(repoPath("jobs", "ACTIVE"));
  const slug = text?.trim();
  return slug && isValidSlug(slug) ? slug : null;
}

export async function listJobs(): Promise<JobSummary[]> {
  let names: string[] = [];
  try {
    names = await fs.readdir(repoPath("jobs"));
  } catch {
    return [];
  }
  const jobs: JobSummary[] = [];
  for (const name of names) {
    if (!isValidSlug(name)) continue;
    const state = await readJobState(name);
    if (!state.status) continue;
    const request = await readRequest(name);
    const tasks = await readTasks(name);
    jobs.push({
      slug: name,
      status: String(state.status),
      mode: String(request.mode ?? state.mode ?? ""),
      company: String(request.company ?? ""),
      role: String(request.role ?? ""),
      created: state.created ? String(state.created) : null,
      finished: state.finished ? String(state.finished) : null,
      rounds: tasks.reduce((max, task) => Math.max(max, task.round), 0),
    });
  }
  return jobs.sort((a, b) => String(b.created).localeCompare(String(a.created)));
}

export async function readFileText(file: string): Promise<string | null> {
  return readText(file);
}
