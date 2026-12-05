"use client";

import { useEffect, useMemo, useState } from "react";

import { type CompareData, type JudgeName, type JudgeVerdict, JUDGES, VIEWABLE_FILES } from "@/lib/compareTypes";
import { type FlaggedUnit, highlightLine, stripForView, worstVerdict } from "@/lib/highlight";

type HighlightMode = "either" | JudgeName;

const JUDGE_LABEL: Record<JudgeName, string> = { openai: "OpenAI", claude: "Claude" };

function label(relative: string): string {
  return relative.split("/").pop()!.replace(".md", "").replace(/_/g, " ");
}

/** The judged units of one run's file, with the verdict to highlight under the chosen mode. */
function flaggedUnits(data: CompareData, run: string, relative: string, mode: HighlightMode): { units: FlaggedUnit[]; total: number } {
  const file = relative.split("/").pop()!;
  const byId = new Map<string, { text: string; verdicts: Partial<Record<JudgeName, { verdict: JudgeVerdict; reason: string }>> }>();
  for (const judge of JUDGES) {
    for (const unit of data.judges[judge]?.units ?? []) {
      if (unit.run !== run || unit.file !== file) continue;
      const entry = byId.get(unit.id) ?? { text: unit.text, verdicts: {} };
      entry.verdicts[judge] = { verdict: unit.verdict, reason: unit.reason };
      byId.set(unit.id, entry);
    }
  }

  const units: FlaggedUnit[] = [];
  for (const [id, entry] of byId) {
    const judges = mode === "either" ? JUDGES : [mode];
    const verdict = worstVerdict(judges.map((judge) => entry.verdicts[judge]?.verdict));
    if (!verdict || verdict === "SUPPORTED") continue;
    const title = [
      id,
      ...JUDGES.filter((judge) => entry.verdicts[judge]).map(
        (judge) => `${JUDGE_LABEL[judge]}: ${entry.verdicts[judge]!.verdict} (${entry.verdicts[judge]!.reason})`,
      ),
    ].join("\n");
    units.push({ text: entry.text, verdict, title });
  }
  return { units, total: byId.size };
}

function useDeliverable(slug: string, run: string | null, relative: string) {
  const [state, setState] = useState<{ key: string; text: string | null; error: string | null }>({ key: "", text: null, error: null });
  const key = `${run}|${relative}`;

  useEffect(() => {
    if (!run) return;
    let cancelled = false;
    fetch(`/api/compare/${slug}/file?run=${encodeURIComponent(run)}&path=${encodeURIComponent(relative)}`, { cache: "no-store" })
      .then(async (response) => {
        const body = await response.json();
        if (cancelled) return;
        setState(response.ok ? { key, text: body.text, error: null } : { key, text: null, error: body.error ?? `HTTP ${response.status}` });
      })
      .catch((error) => !cancelled && setState({ key, text: null, error: String(error) }));
    return () => {
      cancelled = true;
    };
  }, [slug, run, relative, key]);

  return state.key === key ? state : { key, text: null, error: null };
}

function Document({ slug, data, run, relative, mode }: { slug: string; data: CompareData; run: string | null; relative: string; mode: HighlightMode }) {
  const { text, error } = useDeliverable(slug, run, relative);
  const { units, total } = useMemo(() => (run ? flaggedUnits(data, run, relative, mode) : { units: [], total: 0 }), [data, run, relative, mode]);
  const lines = useMemo(() => (text === null ? [] : stripForView(text).split("\n")), [text]);

  if (!run) return <p className="muted">No run selected.</p>;
  const notSupported = units.filter((unit) => unit.verdict === "NOT_SUPPORTED").length;
  const partial = units.filter((unit) => unit.verdict === "PARTIAL").length;
  const errors = units.filter((unit) => unit.verdict === "ERROR").length;

  return (
    <div>
      <div className="row spread doc-head">
        <strong className="mono">{run}</strong>
        <span className="muted small">
          {total === 0 ? "not judged" : `${notSupported} not supported · ${partial} partial${errors ? ` · ${errors} judge errors` : ""} · ${total} units`}
        </span>
      </div>
      {error ? (
        <div className="notice">{error === "no such file" ? `${run} has no ${relative}` : error}</div>
      ) : text === null ? (
        <p className="muted">Loading…</p>
      ) : (
        <div className="doc-view">
          {lines.map((line, index) => (
            <div key={index} className={line.startsWith("#") ? "doc-heading" : undefined}>
              {highlightLine(line, units).map((segment, part) =>
                segment.verdict ? (
                  <mark key={part} className={`unit-${segment.verdict}`} title={segment.title}>
                    {segment.text}
                  </mark>
                ) : (
                  <span key={part}>{segment.text}</span>
                ),
              )}
              {line === "" && " "}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function SideBySide({ slug, data }: { slug: string; data: CompareData }) {
  const baselines = data.runs.filter((run) => run.kind === "baseline").map((run) => run.name);
  const available = VIEWABLE_FILES.filter((file) => data.runs.some((run) => run.deliverables.includes(file)));
  const [chosenFile, setFile] = useState<string>(VIEWABLE_FILES[0]);
  const [chosenBaseline, setBaseline] = useState<string | null>(null);
  const [mode, setMode] = useState<HighlightMode>("either");

  const file = available.includes(chosenFile as (typeof VIEWABLE_FILES)[number]) ? chosenFile : (available[0] ?? VIEWABLE_FILES[0]);
  const baseline = chosenBaseline && baselines.includes(chosenBaseline) ? chosenBaseline : (baselines[0] ?? null);
  const judged = JUDGES.filter((judge) => data.judges[judge]);

  return (
    <section className="panel">
      <h2>Side by side</h2>
      <div className="row viewer-controls">
        <div className="tabs">
          {available.map((name) => (
            <button key={name} className={file === name ? "active" : ""} onClick={() => setFile(name)}>
              {label(name)}
            </button>
          ))}
        </div>
      </div>
      <div className="row viewer-controls">
        <span className="muted">Baseline</span>
        <select value={baseline ?? ""} onChange={(event) => setBaseline(event.target.value)} disabled={!baselines.length}>
          {baselines.length === 0 && <option value="">no baseline runs yet</option>}
          {baselines.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
        <span className="muted">Highlight by</span>
        <select value={mode} onChange={(event) => setMode(event.target.value as HighlightMode)} disabled={!judged.length}>
          <option value="either">either judge (stricter verdict)</option>
          {JUDGES.map((judge) => (
            <option key={judge} value={judge} disabled={!data.judges[judge]}>
              {JUDGE_LABEL[judge]} judge
            </option>
          ))}
        </select>
        <span className="legend">
          <mark className="unit-NOT_SUPPORTED">not supported</mark> <mark className="unit-PARTIAL">partial</mark> <mark className="unit-ERROR">judge error</mark>
        </span>
      </div>
      {!judged.length && <div className="notice">No judge results yet, so nothing is highlighted. Run Judge above.</div>}
      <p className="muted small">Citations are hidden here, as the judges saw the text. Hover a highlight for each judge&apos;s verdict and reason.</p>
      <div className="grid2">
        <Document slug={slug} data={data} run="team" relative={file} mode={mode} />
        <Document slug={slug} data={data} run={baseline} relative={file} mode={mode} />
      </div>
    </section>
  );
}
