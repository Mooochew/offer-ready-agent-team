"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { postJson, usePoll, waitForOp } from "@/lib/usePoll";

type JobsInfo = { canStart: boolean; reasons: string[]; active: string | null; team?: { online: boolean } };
type Check = { label: string; ok: boolean; hint?: string };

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
  const canStart = Boolean(info?.canStart) && missing.length === 0 && busy === null;

  // The server's reasons, sorted into the checklist rows they belong to; anything else is listed as is.
  const serverReasons = info?.reasons ?? [];
  const profileReasons = serverReasons.filter((reason) => /profile|fact/i.test(reason));
  const teamReasons = serverReasons.filter((reason) => /team|agent|pane|herdr|launch/i.test(reason));
  const otherReasons = serverReasons.filter(
    (reason) => !profileReasons.includes(reason) && !teamReasons.includes(reason) && !/active|running/i.test(reason),
  );
  const checks: Check[] = [
    { label: "Profile approved", ok: profileReasons.length === 0, hint: profileReasons[0] },
    { label: "Team online in Herdr", ok: Boolean(info?.team?.online) && teamReasons.length === 0, hint: teamReasons[0] },
    { label: "No other job running", ok: !info?.active, hint: info?.active ? `${info.active} is still running` : undefined },
    { label: "Posting pasted (step 1)", ok: Boolean(posting.trim()) },
    ...(mode === "full" ? [{ label: "Keywords drafted or added (step 3)", ok: keywords.length > 0 }] : []),
    ...otherReasons.map((reason) => ({ label: reason, ok: false })),
  ];

  return (
    <>
      <h1>New job</h1>
      <p className="subtitle">Four steps: paste the posting, pick the mode, draft and trim the keywords, then Start. Nothing to run by hand: the buttons start the scripts.</p>
      {message && <pre className={`notice ${message.kind === "error" ? "error" : "ok"}`} style={{ whiteSpace: "pre-wrap" }}>{message.text}</pre>}

      <div className="grid2">
        <section className="panel">
          <h2><span className="step-badge">1</span> Paste the posting</h2>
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
          <h2><span className="step-badge">2</span> Pick the mode</h2>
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

          <h2 style={{ marginTop: "1.25rem" }}>
            <span className="step-badge">3</span> Keywords ({keywords.length})
          </h2>
          <p className="muted small">
            Click Draft keywords (one quick model call), then remove weak ones and add missing ones. The list is frozen at Start and used
            later to score keyword coverage.
          </p>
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

          <h2 style={{ marginTop: "1.5rem" }}>
            <span className="step-badge">4</span> Start
          </h2>
          <ul className="checklist">
            {checks.map((check) => (
              <li key={check.label} className={check.ok ? "yes" : "no"}>
                {check.label}
                {!check.ok && check.hint && <span className="muted small"> ({check.hint})</span>}
              </li>
            ))}
          </ul>
          <button type="button" onClick={start} disabled={!canStart}>
            {busy === "start" ? "Starting…" : "Start the team"}
          </button>
          <p className="muted small" style={{ marginTop: "0.75rem" }}>
            After Start: the Career Manager writes a task file for each agent and dispatches them in Herdr. You land on the Job page, which
            shows the task board, the review loop and, at the end, the package.
          </p>
        </section>
      </div>
    </>
  );
}
