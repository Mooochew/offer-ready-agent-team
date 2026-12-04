"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { postJson, usePoll, waitForOp } from "@/lib/usePoll";

type JobsInfo = { canStart: boolean; reasons: string[]; active: string | null };

export default function NewJobPage() {
  const router = useRouter();
  const { data: info, refresh } = usePoll<JobsInfo>("/api/jobs", 5000);
  const [posting, setPosting] = useState("");
  const [url, setUrl] = useState("");
  const [notes, setNotes] = useState("");
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [mode, setMode] = useState<"full" | "short">("full");
  const [keywords, setKeywords] = useState<string[]>([]);
  const [newKeyword, setNewKeyword] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  async function draftKeywords() {
    setBusy("keywords");
    setMessage({ kind: "ok", text: "Drafting keywords (one model call)…" });
    const started = await postJson<{ op?: string; error?: string }>("/api/keywords", { posting });
    if (!started.ok || !started.data.op) {
      setMessage({ kind: "error", text: started.data.error ?? "could not start" });
      setBusy(null);
      return;
    }
    const op = await waitForOp(started.data.op);
    const drafted = (op.resultData as { keywords?: string[] } | null)?.keywords;
    if (op.status === "done" && drafted) {
      setKeywords(drafted);
      setMessage({ kind: "ok", text: `${drafted.length} keywords drafted. Edit them: they are frozen when you click Start.` });
    } else {
      setMessage({ kind: "error", text: (op.output ?? []).join("\n") || "drafting failed" });
    }
    setBusy(null);
  }

  function addKeyword() {
    const keyword = newKeyword.trim();
    if (keyword && !keywords.some((existing) => existing.toLowerCase() === keyword.toLowerCase())) {
      setKeywords([...keywords, keyword]);
    }
    setNewKeyword("");
  }

  async function start() {
    setBusy("start");
    setMessage({ kind: "ok", text: "Creating the job and waking the Career Manager…" });
    const result = await postJson<{ slug?: string; error?: string }>("/api/jobs", { posting, url, notes, company, role, mode, keywords });
    setBusy(null);
    if (result.ok && result.data.slug) {
      router.push(`/jobs/${result.data.slug}`);
      return;
    }
    setMessage({ kind: "error", text: result.data.error ?? "submit failed" });
    if (result.data.slug) router.push(`/jobs/${result.data.slug}`);
    await refresh();
  }

  const missing: string[] = [];
  if (!posting.trim()) missing.push("paste the posting");
  if (mode === "full" && keywords.length === 0) missing.push("draft or add keywords (full mode)");
  const reasons = [...(info?.reasons ?? []), ...missing];
  const canStart = Boolean(info?.canStart) && missing.length === 0 && busy === null;

  return (
    <>
      <h1>New job</h1>
      <p className="subtitle">Paste a posting, draft and edit the keywords it will be scored on, then start the team.</p>
      {message && <pre className={`notice ${message.kind === "error" ? "error" : "ok"}`} style={{ whiteSpace: "pre-wrap" }}>{message.text}</pre>}

      <div className="grid2">
        <section className="panel">
          <h2>Posting</h2>
          <label htmlFor="posting">Posting text</label>
          <textarea id="posting" rows={14} value={posting} onChange={(event) => setPosting(event.target.value)} placeholder="Paste the full job posting here" />
          <div className="grid2">
            <div>
              <label htmlFor="company">Company (optional)</label>
              <input id="company" type="text" value={company} onChange={(event) => setCompany(event.target.value)} placeholder="read from the posting" />
            </div>
            <div>
              <label htmlFor="role">Role (optional)</label>
              <input id="role" type="text" value={role} onChange={(event) => setRole(event.target.value)} placeholder="read from the posting" />
            </div>
          </div>
          <label htmlFor="url">Posting URL (reference only, not scraped)</label>
          <input id="url" type="url" value={url} onChange={(event) => setUrl(event.target.value)} />
          <label htmlFor="notes">Company notes (optional)</label>
          <textarea id="notes" rows={4} value={notes} onChange={(event) => setNotes(event.target.value)} />
        </section>

        <section className="panel">
          <h2>Mode</h2>
          <div className="row">
            <button type="button" className={mode === "full" ? "" : "secondary"} onClick={() => setMode("full")}>
              Full
            </button>
            <button type="button" className={mode === "short" ? "" : "secondary"} onClick={() => setMode("short")}>
              Short
            </button>
          </div>
          <p className="muted">
            {mode === "full"
              ? "Resume, cover letter, outreach, 5 STAR answers, 4 Python problems, 5 questions, cheat sheet."
              : "Live-demo mode: resume, cover letter and 2 Python problems. Left out of the metrics."}
          </p>

          <h2 style={{ marginTop: "1.25rem" }}>Keywords ({keywords.length})</h2>
          <button type="button" className="secondary" disabled={!posting.trim() || busy !== null} onClick={draftKeywords}>
            {busy === "keywords" ? "Drafting…" : "Draft keywords"}
          </button>
          <div className="chips" style={{ margin: "0.75rem 0" }}>
            {keywords.map((keyword) => (
              <span className="chip" key={keyword}>
                {keyword}
                <button type="button" aria-label={`remove ${keyword}`} onClick={() => setKeywords(keywords.filter((item) => item !== keyword))}>
                  ×
                </button>
              </span>
            ))}
          </div>
          <div className="row" style={{ flexWrap: "nowrap" }}>
            <input
              type="text"
              value={newKeyword}
              placeholder="add a keyword"
              onChange={(event) => setNewKeyword(event.target.value)}
              onKeyDown={(event) => event.key === "Enter" && addKeyword()}
            />
            <button type="button" className="secondary" onClick={addKeyword} disabled={!newKeyword.trim()}>
              Add
            </button>
          </div>

          <div style={{ marginTop: "1.5rem" }}>
            <button type="button" onClick={start} disabled={!canStart}>
              {busy === "start" ? "Starting…" : "Start"}
            </button>
            {!canStart && reasons.length > 0 && (
              <ul className="muted" style={{ marginTop: "0.5rem" }}>
                {reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>
    </>
  );
}
