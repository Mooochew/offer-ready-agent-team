"use client";

import { useState } from "react";

import { type CompareData, type Verdict, JUDGES, VERDICTS } from "@/lib/compareTypes";
import { postJson } from "@/lib/usePoll";

import { percent } from "./MetricsTable";

const VERDICT_LABEL: Record<Verdict, string> = { SUPPORTED: "Supported", PARTIAL: "Partly", NOT_SUPPORTED: "Not supported" };
const JUDGE_LABEL = { openai: "OpenAI", claude: "Claude" };

type SaveReply = { ok?: boolean; error?: string; agreementError?: string; saved?: number };

export default function HumanCheckForm({ slug, data, onSaved }: { slug: string; data: CompareData; onSaved: () => Promise<void> }) {
  const sample = data.humanSample;
  const saved = data.humanCheck;
  // Answers start from the saved check and are edited locally until the next save.
  const [edits, setEdits] = useState<Record<string, Verdict>>({});
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ tone: "ok" | "error" | "warn"; text: string } | null>(null);

  if (!sample) {
    return (
      <section className="panel">
        <h2>Human check</h2>
        <p className="muted">No sample yet. Click Sample claims above: it draws 10 claim units from the team and 10 from baseline-openai-1.</p>
      </section>
    );
  }

  const answers: Record<string, Verdict> = { ...(saved?.answers ?? {}), ...edits };
  const answered = sample.units.filter((unit) => answers[unit.key]).length;

  async function save() {
    setSaving(true);
    setMessage(null);
    const { ok, data: reply } = await postJson<SaveReply>(`/api/compare/${slug}`, { action: "human_check", answers });
    setSaving(false);
    if (!ok) {
      setMessage({ tone: "error", text: reply.error ?? "could not save" });
      return;
    }
    setEdits({});
    setMessage(
      reply.agreementError
        ? { tone: "warn", text: `Saved ${reply.saved} answers, but agreement could not be computed: ${reply.agreementError}` }
        : { tone: "ok", text: `Saved ${reply.saved} answers.` },
    );
    await onSaved();
  }

  return (
    <section className="panel">
      <div className="row spread">
        <h2>Human check</h2>
        <span className="muted">
          {answered}/{sample.units.length} answered
          {saved?.saved_at && ` · saved ${saved.saved_at.replace("T", " ")}`}
        </span>
      </div>
      <p className="muted">
        {sample.units.length} claim units in a fixed shuffled order (seed {sample.seed ?? "?"}), half from the team and half from a baseline. The source is
        hidden. Is each claim supported by the facts it cites?
      </p>

      {saved?.agreement && (
        <div className="agreement row">
          {JUDGES.map((judge) => {
            const result = saved.agreement?.[judge];
            return (
              <div key={judge} className="agreement-box">
                <div className="muted small">Agreement with the {JUDGE_LABEL[judge]} judge</div>
                {result && result.compared === 0 ? (
                  <strong>
                    n/a <span className="muted">(0 compared)</span>
                  </strong>
                ) : result ? (
                  <strong>
                    {percent(result.rate)} <span className="muted">({result.agree}/{result.compared})</span>
                  </strong>
                ) : (
                  <span className="muted">no judge results</span>
                )}
              </div>
            );
          })}
        </div>
      )}

      <ol className="human-units">
        {sample.units.map((unit) => (
          <li key={unit.key} className={answers[unit.key] ? "answered" : ""}>
            <div className="human-claim">{unit.text}</div>
            {unit.facts.length > 0 ? (
              <ul className="human-facts">
                {unit.facts.map((fact) => (
                  <li key={fact.id}>
                    <span className="mono">{fact.id}</span> {fact.text}
                  </li>
                ))}
              </ul>
            ) : (
              <div className="muted small">No facts cited.</div>
            )}
            <div className="row radio-row">
              {VERDICTS.map((verdict) => (
                <label key={verdict} className="radio">
                  <input
                    type="radio"
                    name={unit.key}
                    value={verdict}
                    checked={answers[unit.key] === verdict}
                    onChange={() => setEdits((current) => ({ ...current, [unit.key]: verdict }))}
                  />
                  {VERDICT_LABEL[verdict]}
                </label>
              ))}
            </div>
          </li>
        ))}
      </ol>

      {message && <div className={`notice ${message.tone === "warn" ? "" : message.tone}`}>{message.text}</div>}
      <div className="row">
        <button onClick={save} disabled={saving || answered === 0}>
          {saving ? "Saving…" : "Save answers"}
        </button>
        {answered < sample.units.length && <span className="muted">Unanswered units are left out of the agreement.</span>}
      </div>
    </section>
  );
}
