"use client";

import type { ReactNode } from "react";

import { type CompareData, type Limit, type RunMetrics, JUDGES, compareRunNames } from "@/lib/compareTypes";

type Cell = { value: ReactNode; ok?: boolean | null; title?: string };
type Row = { label: string; hint?: string; cell: (run: string, metrics: RunMetrics | undefined) => Cell | null };
type Group = { title: string; rows: Row[] };

const JUDGE_LABEL = { openai: "OpenAI", claude: "Claude" };

const LIMIT_ROWS: { key: string; label: string }[] = [
  { key: "resume_words", label: "Resume words" },
  { key: "cover_letter_words", label: "Cover letter words" },
  { key: "linkedin_note_chars", label: "LinkedIn note chars" },
  { key: "star_answers", label: "STAR answers" },
  { key: "problems", label: "Practice problems" },
  { key: "questions", label: "Interview questions" },
];

export function percent(value: number | null | undefined, digits = 0): string {
  return typeof value === "number" && Number.isFinite(value) ? `${(value * 100).toFixed(digits)}%` : "–";
}

function minutes(seconds: number | null | undefined): string {
  if (typeof seconds !== "number") return "–";
  return seconds >= 120 ? `${Math.round(seconds / 60)} min` : `${Math.round(seconds)} s`;
}

function limitCell(limit: Limit | boolean | null | undefined): Cell | null {
  if (limit === undefined) return null;
  if (limit === null || typeof limit === "boolean") return { value: <span className="muted">n/a</span> };
  const bound = limit.max !== undefined ? `≤ ${limit.max}` : limit.expected !== undefined ? `of ${limit.expected}` : "";
  return { value: limit.value === null ? "missing" : `${limit.value} ${bound}`.trim(), ok: limit.ok };
}

function buildGroups(data: CompareData): Group[] {
  const metricRows: Row[] = [
    {
      label: "Output contract",
      hint: "validate_outputs.py on writer and coach",
      cell: (_run, m) =>
        m?.contract
          ? {
              value: m.contract.ok ? "kept" : `broken (${m.contract.failed.length})`,
              ok: m.contract.ok,
              title: m.contract.failed.join("\n"),
            }
          : null,
    },
    {
      label: "Citation coverage",
      hint: "claim units with an [F##] citation",
      cell: (_run, m) =>
        m?.citations
          ? {
              value: `${percent(m.citations.coverage)} (${m.citations.cited}/${m.citations.units})`,
              ok: m.citations.coverage >= 1 && m.citations.unknown_ids === 0,
              title: m.citations.unknown_ids ? `${m.citations.unknown_ids} unknown fact ids` : undefined,
            }
          : null,
    },
  ];

  const judgeRows: Row[] = JUDGES.map((judge) => ({
    label: `Unsupported claims (${JUDGE_LABEL[judge]} judge)`,
    hint: data.judges[judge]?.model ? `NOT_SUPPORTED / units, ${data.judges[judge]?.model}` : "NOT_SUPPORTED / units",
    cell: (run) => {
      const summary = data.judges[judge]?.summary?.[run];
      if (!summary) return null;
      return {
        value: (
          <>
            {percent(summary.unsupported_rate, 1)} ({summary.not_supported}/{summary.units})
            {summary.partial > 0 && <span className="muted"> · {summary.partial} partial</span>}
            {(summary.errors ?? 0) > 0 && <span className="cell-bad"> · {summary.errors} errors</span>}
          </>
        ),
        ok: summary.not_supported === 0 && !summary.errors,
        title: summary.errors ? `${summary.errors} units have no usable verdict (ERROR); rerun Judge to retry them` : undefined,
      };
    },
  }));

  const keywordRow: Row = {
    label: "Keyword coverage",
    hint: "keywords frozen at submit",
    cell: (_run, m) =>
      m?.keywords
        ? {
            value: `${percent(m.keywords.coverage)} (${m.keywords.found.length}/${m.keywords.found.length + m.keywords.missing.length})`,
            title: m.keywords.missing.length ? `missing: ${m.keywords.missing.join(", ")}` : "all found",
          }
        : null,
  };

  const limitRows: Row[] = [
    ...LIMIT_ROWS.map(({ key, label }) => ({ label, cell: (_run: string, m: RunMetrics | undefined) => limitCell(m?.limits?.[key]) })),
    {
      label: "All limits respected",
      cell: (_run, m) =>
        m?.limits && typeof m.limits.all_ok === "boolean" ? { value: m.limits.all_ok ? "yes" : "no", ok: m.limits.all_ok } : null,
    },
  ];

  const testRow: Row = {
    label: "Own-test pass rate",
    hint: "each problem's shipped tests on its own solution",
    cell: (_run, m) => {
      if (!m?.tests) return null;
      const problems = Object.entries(m.tests.problems ?? {});
      const passed = problems.filter(([, result]) => result.ok).length;
      return {
        value: `${percent(m.tests.pass_rate)} (${passed}/${problems.length})`,
        ok: m.tests.pass_rate === 1,
        title: problems.map(([name, result]) => `${name}: ${result.passed} passed, ${result.failed} failed`).join("\n"),
      };
    },
  };

  const criteria = data.rubric?.criteria ?? [];
  const rubricRows: Row[] = criteria.map((criterion) => ({
    label: `Rubric: ${criterion.replace(/_/g, " ")}`,
    hint: "blind A/B, 1-5, mean over pairs",
    cell: (run) => {
      const value = data.rubric?.mean?.[run]?.[criterion];
      return typeof value === "number" ? { value: value.toFixed(2) } : null;
    },
  }));

  const processRows: Row[] = [
    { label: "Tasks", cell: (_run, m) => (m?.process ? { value: m.process.tasks } : null) },
    { label: "Revision rounds", cell: (_run, m) => (m?.process ? { value: m.process.revision_rounds } : null) },
    {
      label: "Issues caught by reviewers",
      cell: (_run, m) =>
        m?.process
          ? {
              value: m.process.reviews.reduce((sum, review) => sum + (review.issues ?? 0), 0),
              title: m.process.reviews.map((review) => `${review.id}: ${review.verdict}, ${review.issues} issues`).join("\n"),
            }
          : null,
    },
    { label: "Wall time", cell: (_run, m) => (m?.process ? { value: minutes(m.process.duration_s) } : null) },
  ];

  return [
    { title: "Grounding", rows: [...metricRows, ...judgeRows] },
    { title: "Fit and limits", rows: [keywordRow, ...limitRows] },
    { title: "Prep pack", rows: [testRow] },
    ...(rubricRows.length ? [{ title: "Quality rubric", rows: rubricRows }] : []),
    { title: "Process (team only)", rows: processRows },
  ];
}

/** Every run that has a folder or metrics: team first, then baselines (including broken ones). */
export function columnRuns(data: CompareData): string[] {
  const names = new Set<string>(data.runs.map((run) => run.name));
  for (const name of Object.keys(data.metrics?.runs ?? {})) names.add(name);
  for (const judge of JUDGES) for (const name of Object.keys(data.judges[judge]?.summary ?? {})) names.add(name);
  return [...names].sort(compareRunNames);
}

export default function MetricsTable({ data }: { data: CompareData }) {
  const runs = columnRuns(data);
  const groups = buildGroups(data);
  const metricsFor = (run: string) => data.metrics?.runs?.[run];

  return (
    <section className="panel">
      <div className="row spread">
        <h2>Metrics</h2>
        <span className="muted">
          {data.metrics?.generated_at ? `evaluated ${data.metrics.generated_at.replace("T", " ")}` : "not evaluated yet"}
        </span>
      </div>
      {!data.metrics && Object.keys(data.judges).length === 0 && (
        <div className="notice">No metrics yet. Run Evaluate (and Judge) above; until then the table shows only the runs.</div>
      )}
      <div className="table-scroll">
        <table className="compare-table">
          <thead>
            <tr>
              <th>Metric</th>
              {runs.map((run) => (
                <th key={run} className="mono">
                  {run}
                  {run !== "team" && !metricsFor(run) && data.metrics && <div className="muted">not evaluated</div>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {groups.map((group) => (
              <GroupRows key={group.title} group={group} runs={runs} metricsFor={metricsFor} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function GroupRows({ group, runs, metricsFor }: { group: Group; runs: string[]; metricsFor: (run: string) => RunMetrics | undefined }) {
  return (
    <>
      <tr className="group-row">
        <td colSpan={runs.length + 1}>{group.title}</td>
      </tr>
      {group.rows.map((row) => (
        <tr key={row.label}>
          <td>
            {row.label}
            {row.hint && <div className="muted small">{row.hint}</div>}
          </td>
          {runs.map((run) => {
            const cell = row.cell(run, metricsFor(run));
            if (!cell) return <td key={run} className="muted">–</td>;
            const tone = cell.ok === true ? "cell-ok" : cell.ok === false ? "cell-bad" : "";
            return (
              <td key={run} className={tone} title={cell.title}>
                {cell.value}
              </td>
            );
          })}
        </tr>
      ))}
    </>
  );
}
