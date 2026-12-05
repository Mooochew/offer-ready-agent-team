"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import type { CompareData, Run } from "@/lib/compareTypes";
import { postJson, usePoll } from "@/lib/usePoll";

import HumanCheckForm from "./HumanCheckForm";
import MetricsTable from "./MetricsTable";
import SideBySide from "./SideBySide";

type ActionKey = "baseline-openai" | "baseline-claude" | "evaluate" | "judge" | "sample";
// "errors": judge.py finished and wrote its files, but some units ended as ERROR (it exits 1 so a rerun retries them).
type OpState = { id: string; status: "starting" | "running" | "done" | "errors" | "failed"; output?: string[] };

const JUDGE_ERRORS = /unit verdicts are ERROR/;

const ACTIONS: { key: ActionKey; label: string; body: Record<string, unknown>; help: string }[] = [
  { key: "baseline-openai", label: "Baselines: OpenAI ×2", body: { action: "baseline", backend: "openai", n: 2 }, help: "one prompt, BASELINE_OPENAI_MODEL" },
  { key: "baseline-claude", label: "Baselines: Claude ×2", body: { action: "baseline", backend: "claude", n: 2 }, help: "one prompt, claude print mode" },
  { key: "evaluate", label: "Evaluate", body: { action: "evaluate" }, help: "deterministic metrics → metrics.json" },
  { key: "judge", label: "Judge", body: { action: "judge" }, help: "claim units (OpenAI + Claude) and the blind rubric" },
  { key: "sample", label: "Sample claims", body: { action: "sample" }, help: "10 + 10 units for the human check" },
];

function storageKey(slug: string) {
  return `offer-ready-compare-ops:${slug}`;
}

/** Background ops started from this page, kept in localStorage so a reload keeps showing their status. */
function useOps(slug: string, onFinished: () => void) {
  const [ops, setOps] = useState<Partial<Record<ActionKey, OpState>>>({});

  useEffect(() => {
    try {
      const parsed = JSON.parse(window.localStorage.getItem(storageKey(slug)) ?? "{}") as Partial<Record<ActionKey, OpState>>;
      // A start that never got its op id (page closed mid-request) has nothing to poll.
      const stored = Object.fromEntries(Object.entries(parsed).filter(([, op]) => op && op.id && op.status !== "starting"));
      // Reading browser storage only after mount keeps the server and client render identical.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setOps(stored);
    } catch {
      setOps({});
    }
  }, [slug]);

  useEffect(() => {
    window.localStorage.setItem(storageKey(slug), JSON.stringify(ops));
  }, [slug, ops]);

  const running = Object.values(ops).some((op) => op && (op.status === "running" || op.status === "starting"));

  useEffect(() => {
    if (!running) return;
    const timer = setInterval(async () => {
      const entries = Object.entries(ops).filter(([, op]) => op && op.status === "running") as [ActionKey, OpState][];
      let finished = false;
      const updates: Partial<Record<ActionKey, OpState>> = {};
      for (const [key, op] of entries) {
        const response = await fetch(`/api/ops/${op.id}`, { cache: "no-store" }).catch(() => null);
        if (!response) continue;
        if (response.status === 404) {
          updates[key] = { ...op, status: "failed", output: ["the op's status file is gone"] };
          continue;
        }
        const body = await response.json().catch(() => null);
        if (body && body.status !== "running") {
          const output: string[] = body.output ?? [];
          const judgeErrors = key === "judge" && body.status === "failed" && output.some((line) => JUDGE_ERRORS.test(line));
          updates[key] = { id: op.id, status: judgeErrors ? "errors" : body.status, output };
          finished = true;
        }
      }
      if (Object.keys(updates).length) setOps((current) => ({ ...current, ...updates }));
      if (finished) onFinished();
    }, 1500);
    return () => clearInterval(timer);
  }, [ops, running, onFinished]);

  const start = useCallback(
    async (key: ActionKey, body: Record<string, unknown>) => {
      setOps((current) => ({ ...current, [key]: { id: "", status: "starting" } }));
      const { ok, data } = await postJson<{ op?: string; error?: string }>(`/api/compare/${slug}`, body);
      setOps((current) => ({
        ...current,
        [key]: ok && data.op ? { id: data.op, status: "running" } : { id: "", status: "failed", output: [data.error ?? "could not start"] },
      }));
    },
    [slug],
  );

  return { ops, running, start };
}

function RunButtons({ data, ops, start }: { data: CompareData; ops: Partial<Record<ActionKey, OpState>>; start: (key: ActionKey, body: Record<string, unknown>) => void }) {
  const hasRun = (backend: string) => data.runs.some((run) => run.backend === backend);
  return (
    <section className="panel">
      <h2>Runs</h2>
      <p className="muted small">
        Order: both baselines, then Evaluate, Judge and Sample claims, then the human check. Each step is a background job; baselines and the judges
        call models.
      </p>
      <div className="op-grid">
        {ACTIONS.map((action) => {
          const op = ops[action.key];
          const busy = op?.status === "running" || op?.status === "starting";
          const backend = action.key.startsWith("baseline-") ? action.key.replace("baseline-", "") : null;
          const alreadyRun = backend ? hasRun(backend) : false;
          return (
            <div key={action.key} className="op-card">
              <div className="row spread">
                <button onClick={() => start(action.key, action.body)} disabled={busy || alreadyRun} title={alreadyRun ? "runs exist; they are never overwritten" : undefined}>
                  {busy ? "Running…" : action.label}
                </button>
                {op && (
                  <span className={`pill ${op.status === "starting" ? "running" : op.status === "errors" ? "cancelled" : op.status}`}>
                    {op.status === "errors" ? "done with errors" : op.status}
                  </span>
                )}
              </div>
              <div className="muted small">{alreadyRun ? "done: runs exist and are never overwritten" : action.help}</div>
              {(op?.status === "failed" || op?.status === "errors") && op.output && op.output.length > 0 && <div className="op-output">{op.output.slice(-6).join("\n")}</div>}
            </div>
          );
        })}
      </div>
    </section>
  );
}

function BaselineRuns({ runs }: { runs: Run[] }) {
  const baselines = runs.filter((run) => run.kind === "baseline");
  return (
    <section className="panel">
      <h2>Baseline runs</h2>
      {baselines.length === 0 ? (
        <p className="muted">No baseline runs yet.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Run</th>
              <th>Model</th>
              <th>Time</th>
              <th>Contract</th>
              <th>Files</th>
            </tr>
          </thead>
          <tbody>
            {baselines.map((run) => {
              const info = run.runJson;
              const failed = Object.values(info?.validation?.roles ?? {})
                .flatMap((role) => role.checks ?? [])
                .filter((check) => !check.ok);
              const split = info?.split;
              return (
                <tr key={run.name}>
                  <td className="mono">{run.name}</td>
                  <td className="mono">{info?.model ?? "–"}</td>
                  <td>{typeof info?.duration_s === "number" ? `${Math.round(info.duration_s)} s` : "–"}</td>
                  <td>
                    {!info ? (
                      <span className="pill failed">{run.runJsonState === "invalid" ? "run.json unreadable" : "no run.json"}</span>
                    ) : info.validation?.ok ? (
                      <span className="pill ok">kept</span>
                    ) : (
                      <>
                        <span className="pill failed">broken</span>
                        <ul className="small check-list">
                          {failed.map((check, index) => (
                            <li key={index}>
                              {check.role ? `${check.role}: ` : ""}
                              {check.check}
                              {check.detail ? <span className="muted"> ({check.detail})</span> : null}
                            </li>
                          ))}
                        </ul>
                      </>
                    )}
                  </td>
                  <td className="small">
                    {split ? (
                      <>
                        {split.written?.length ?? 0} written
                        {split.missing?.length ? <div className="cell-bad">missing: {split.missing.join(", ")}</div> : null}
                        {split.unexpected?.length ? <div className="muted">unexpected: {split.unexpected.join(", ")}</div> : null}
                      </>
                    ) : (
                      "–"
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}

function Methodology({ data }: { data: CompareData }) {
  const baselineCount = data.runs.filter((run) => run.kind === "baseline").length;
  return (
    <section className="panel methodology">
      <h2>Methodology and limitations</h2>
      <ul>
        <li>
          <strong>One team run</strong> against {baselineCount || "the"} baseline run{baselineCount === 1 ? "" : "s"}. The team&apos;s numbers come from a
          single run, so they carry run-to-run noise that this table cannot show.
        </li>
        <li>
          <strong>The team can run tests; baselines can&apos;t.</strong> Code QA runs pytest during review, while a baseline writes its tests blind in one
          reply. The own-test pass rate favors the team by design.
        </li>
        <li>
          <strong>Two judge families</strong> (OpenAI and Claude) check unsupported claims, because the Hiring Manager that reviewed the team is an OpenAI
          model and a same-family judge could share its blind spots. Judges see citation-stripped text and the cited facts only, never file, folder, run or
          tool names.
        </li>
        <li>
          <strong>Python-only practice problems.</strong> The prep pack&apos;s problems and tests are Python, so the pass rate says nothing about other
          languages.
        </li>
        <li>
          <strong>Keyword list frozen at submit.</strong> Keyword coverage uses the list saved when the job was submitted, not one drafted after seeing any
          output.
        </li>
        <li>
          <strong>Blind A/B rubric with a saved mapping.</strong> The rubric judge sees two packs labeled only A and B in random order; the label mapping
          is saved to judge-mapping.json before any call and used to de-blind the scores.
        </li>
        <li>
          <strong>Every baseline run is reported</strong>, including runs that broke the output contract. A broken contract is a result, not a retry.
        </li>
        <li>
          <strong>The human check is small:</strong> 20 units (10 team, 10 baseline-openai-1). It is a sanity check on the judges, not a statistical test.
        </li>
      </ul>
    </section>
  );
}

export default function CompareView({ slug }: { slug: string }) {
  const [pollActive, setPollActive] = useState(false);
  const { data, error, refresh } = usePoll<CompareData>(`/api/compare/${slug}`, 3000, pollActive);
  const onFinished = useCallback(() => void refresh(), [refresh]);
  const { ops, running, start } = useOps(slug, onFinished);

  // Refresh the data on a timer only while an op runs (baseline folders appear as they are written).
  if (running !== pollActive) setPollActive(running);

  if (error && !data) return <div className="notice error">{error}</div>;
  if (!data) return <p className="muted">Loading…</p>;

  const title = data.job.role && data.job.company ? `${data.job.role} at ${data.job.company}` : slug;

  return (
    <>
      <h1>Compare</h1>
      <p className="subtitle">
        {title} · <span className="mono">{slug}</span> · <Link href={`/jobs/${slug}`}>back to the job</Link>
        {data.job.status && data.job.status !== "done" && <span className={`pill ${data.job.status}`}> job {data.job.status}</span>}
      </p>

      {data.missing.length > 0 && (
        <div className="notice">
          Not there yet: <span className="mono">{data.missing.join(", ")}</span>. The page shows what exists.
        </div>
      )}

      <RunButtons data={data} ops={ops} start={start} />
      <MetricsTable data={data} />
      <BaselineRuns runs={data.runs} />
      <SideBySide slug={slug} data={data} />
      <HumanCheckForm slug={slug} data={data} onSaved={refresh} />
      <Methodology data={data} />
    </>
  );
}
