// Mirrors scripts/common.py: the repo root, slug rules, and paths that must stay inside the root.
import path from "node:path";

import { RUN_NAME_PATTERN } from "./compareTypes";

export { RUN_NAME_PATTERN };

export const SLUG_PATTERN = /^[a-z0-9-]+$/;
export const FACT_ID_PATTERN = /^F\d{2,}$/;
export const OP_ID_PATTERN = /^[a-f0-9]{16}$/;

export class PathError extends Error {
  status = 400;
}

export function repoRoot(): string {
  const configured = process.env.REPO_ROOT;
  return path.resolve(configured && configured.trim() ? configured : path.join(process.cwd(), ".."));
}

/** The repo holding the code (scripts/, the venv), which a sandbox REPO_ROOT may not contain. */
export function codeRoot(): string {
  const configured = process.env.CODE_ROOT;
  return path.resolve(configured && configured.trim() ? configured : path.join(process.cwd(), ".."));
}

export function isValidSlug(slug: string): boolean {
  return SLUG_PATTERN.test(slug) && !slug.startsWith("-") && !slug.endsWith("-");
}

export function assertSlug(slug: string): string {
  if (!isValidSlug(slug)) {
    throw new PathError(`invalid slug: ${JSON.stringify(slug)}`);
  }
  return slug;
}

/** Join `relative` under `root`, refusing anything that resolves outside it. */
export function resolveInside(root: string, relative: string): string {
  const base = path.resolve(root);
  const target = path.resolve(base, relative);
  if (target !== base && !target.startsWith(base + path.sep)) {
    throw new PathError("path escapes its folder");
  }
  return target;
}

export function repoPath(...parts: string[]): string {
  return resolveInside(repoRoot(), path.join(...parts));
}

export function jobDir(slug: string): string {
  return repoPath("jobs", assertSlug(slug));
}

export function evalDir(slug: string): string {
  return repoPath("eval_data", assertSlug(slug));
}

export function profileDir(): string {
  return repoPath("profile");
}

/** The folder of one Compare run: the job folder for `team`, else eval_data/<slug>/<run>/. */
export function runDir(slug: string, run: string): string {
  if (!RUN_NAME_PATTERN.test(run)) {
    throw new PathError(`invalid run: ${JSON.stringify(run)}`);
  }
  return run === "team" ? jobDir(slug) : resolveInside(evalDir(slug), run);
}
