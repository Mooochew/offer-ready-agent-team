// Marks judged claim units inside a deliverable's text for the Compare side-by-side viewer.
import type { JudgeVerdict } from "./compareTypes";

// Same rule as scripts/strip_citations.py, plus bold/italic markers, which claim units drop too.
const CITATIONS = /[ \t]*(?:\[F\d{2,}\])+/g;

export function stripForView(text: string): string {
  return text
    .replace(/\r\n/g, "\n")
    .replace(CITATIONS, "")
    .replace(/[ \t]+([.,;:!?])/g, "$1")
    .replace(/[ \t]+$/gm, "")
    .replace(/\*\*|__/g, "");
}

export type FlaggedUnit = { text: string; verdict: JudgeVerdict; title: string };
export type Segment = { text: string; verdict: JudgeVerdict | null; title?: string };

// ERROR (no usable answer) ranks below a real PARTIAL or NOT_SUPPORTED from the other judge.
const RANK: Record<JudgeVerdict, number> = { SUPPORTED: 0, ERROR: 1, PARTIAL: 2, NOT_SUPPORTED: 3 };
const PREFIX_LENGTH = 40;

/** Where a unit sits in one line: the whole unit if it is there, else its opening words to the end of that sentence. */
function locate(line: string, unitText: string): [number, number] | null {
  const needle = stripForView(unitText).trim();
  if (!needle) return null;
  const whole = line.indexOf(needle);
  if (whole >= 0) return [whole, whole + needle.length];

  const prefix = needle.slice(0, PREFIX_LENGTH);
  if (prefix.length < 12) return null;
  const start = line.indexOf(prefix);
  if (start < 0) return null;
  const sentenceEnd = line.slice(start + prefix.length).search(/[.!?](\s|$)/);
  return [start, sentenceEnd < 0 ? line.length : start + prefix.length + sentenceEnd + 1];
}

/** Split one line into plain and marked segments; the stronger verdict wins where units overlap. */
export function highlightLine(line: string, units: FlaggedUnit[]): Segment[] {
  const ranges: { start: number; end: number; unit: FlaggedUnit }[] = [];
  for (const unit of units) {
    const found = locate(line, unit.text);
    if (found) ranges.push({ start: found[0], end: found[1], unit });
  }
  if (!ranges.length) return [{ text: line, verdict: null }];

  ranges.sort((a, b) => a.start - b.start || RANK[b.unit.verdict] - RANK[a.unit.verdict]);
  const segments: Segment[] = [];
  let cursor = 0;
  for (const range of ranges) {
    if (range.end <= cursor) continue;
    const start = Math.max(range.start, cursor);
    if (start > cursor) segments.push({ text: line.slice(cursor, start), verdict: null });
    segments.push({ text: line.slice(start, range.end), verdict: range.unit.verdict, title: range.unit.title });
    cursor = range.end;
  }
  if (cursor < line.length) segments.push({ text: line.slice(cursor), verdict: null });
  return segments;
}

export function worstVerdict(verdicts: (JudgeVerdict | undefined)[]): JudgeVerdict | null {
  let worst: JudgeVerdict | null = null;
  for (const verdict of verdicts) {
    if (verdict && (worst === null || RANK[verdict] > RANK[worst])) worst = verdict;
  }
  return worst;
}
