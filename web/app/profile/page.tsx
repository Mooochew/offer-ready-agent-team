"use client";

import { useState } from "react";

import { postJson, usePoll, waitForOp } from "@/lib/usePoll";

type Fact = { id: string; text: string; source: string; verified: boolean; status: string };
type Profile = {
  resume: string | null;
  bank: { facts: Fact[]; next_id: number } | null;
  approval: { approved: boolean; reason: string };
  uploads: string[];
};

const STATUS_LABEL: Record<string, string> = {
  verified: "verified",
  added: "added by you",
  unverified: "unverified",
  accepted_unverified: "accepted",
};

export default function ProfilePage() {
  const { data, error, refresh } = usePoll<Profile>("/api/profile", 0, false);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<{ kind: "ok" | "error"; text: string } | null>(null);
  const [pasted, setPasted] = useState("");
  const [newFact, setNewFact] = useState("");
  const [editing, setEditing] = useState<{ id: string; text: string } | null>(null);

  async function act(label: string, body: Record<string, unknown>) {
    setBusy(label);
    setMessage(null);
    const result = await postJson<{ message?: string; error?: string }>("/api/profile", body);
    setMessage({ kind: result.ok ? "ok" : "error", text: result.data.message || result.data.error || label });
    setBusy(null);
    await refresh();
    return result.ok;
  }

  async function upload(file: File) {
    setBusy("upload");
    setMessage(null);
    const form = new FormData();
    form.append("file", file);
    const response = await fetch("/api/profile", { method: "POST", body: form });
    const body = await response.json().catch(() => ({}));
    setMessage({ kind: response.ok ? "ok" : "error", text: body.message || body.error || "upload finished" });
    setBusy(null);
    await refresh();
  }

  async function draftFacts() {
    const exists = Boolean(data?.bank);
    if (exists && !window.confirm("A fact bank already exists. Drafting again backs it up and replaces it, and you'll need to re-approve. Continue?")) {
      return;
    }
    setBusy("draft");
    setMessage({ kind: "ok", text: "Drafting facts (one model call)…" });
    const started = await postJson<{ op?: string; error?: string }>("/api/profile", { action: "draft", force: exists });
    if (!started.ok || !started.data.op) {
      setMessage({ kind: "error", text: started.data.error ?? "could not start drafting" });
      setBusy(null);
      return;
    }
    const op = await waitForOp(started.data.op);
    setMessage({ kind: op.status === "done" ? "ok" : "error", text: (op.output ?? []).join("\n") || op.status });
    setBusy(null);
    await refresh();
  }

  if (error) return <div className="notice error">Could not load the profile: {error}</div>;
  if (!data) return <p className="muted">Loading…</p>;

  const facts = data.bank?.facts ?? [];
  const blocking = facts.filter((fact) => fact.status === "unverified");

  return (
    <>
      <h1>Profile</h1>
      <p className="subtitle">
        The team can only claim what is in the fact bank you approve. Upload your resume, draft facts, fix them, then approve.
      </p>

      <div className="row" style={{ marginBottom: "1rem" }}>
        <span className={`pill ${data.approval.approved ? "ok" : "offline"}`}>
          {data.approval.approved ? "Approved" : "Not approved"}
        </span>
        <span className="muted">{data.approval.reason}</span>
      </div>

      {message && <pre className={`notice ${message.kind === "error" ? "error" : "ok"}`} style={{ whiteSpace: "pre-wrap" }}>{message.text}</pre>}

      <div className="grid2">
        <section className="panel">
          <h2>1. Resume</h2>
          <label htmlFor="upload">Upload PDF or DOCX</label>
          <input
            id="upload"
            type="file"
            accept=".pdf,.docx,.md,.txt"
            disabled={busy !== null}
            onChange={(event) => event.target.files?.[0] && upload(event.target.files[0])}
          />
          <label htmlFor="paste">…or paste the text (best for two-column PDFs)</label>
          <textarea id="paste" rows={5} value={pasted} onChange={(event) => setPasted(event.target.value)} />
          <div className="row" style={{ marginTop: "0.5rem" }}>
            <button className="secondary" disabled={!pasted.trim() || busy !== null} onClick={() => act("paste", { action: "paste", text: pasted })}>
              Use pasted text
            </button>
          </div>
          {data.uploads.length > 0 && <p className="muted">Uploads: {data.uploads.join(", ")}</p>}
        </section>

        <section className="panel">
          <h2>2. Parsed text</h2>
          {data.resume ? (
            <pre className="quote" style={{ maxHeight: 260, overflow: "auto" }}>{data.resume}</pre>
          ) : (
            <p className="muted">No resume yet.</p>
          )}
          <div className="row" style={{ marginTop: "0.5rem" }}>
            <button disabled={!data.resume || busy !== null} onClick={draftFacts}>
              {busy === "draft" ? "Drafting…" : data.bank ? "Re-draft facts" : "Draft facts"}
            </button>
          </div>
        </section>
      </div>

      <section className="panel">
        <div className="row spread">
          <h2>3. Fact bank ({facts.length} facts, {blocking.length} unverified)</h2>
          <button
            disabled={!data.bank || blocking.length > 0 || busy !== null}
            title={blocking.length ? "Fix, delete or accept every unverified fact first" : ""}
            onClick={() => act("approve", { action: "approve" })}
          >
            Approve
          </button>
        </div>
        {blocking.length > 0 && (
          <div className="notice">Unverified facts (highlighted) block approval: their quote wasn&apos;t found in your resume. Edit, delete, or accept each one after checking it.</div>
        )}
        {facts.length === 0 ? (
          <p className="muted">No facts yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th style={{ width: 60 }}>ID</th>
                <th>Fact</th>
                <th style={{ width: "32%" }}>Source quote</th>
                <th style={{ width: 110 }}>Status</th>
                <th style={{ width: 170 }} />
              </tr>
            </thead>
            <tbody>
              {facts.map((fact) => (
                <tr key={fact.id} className={fact.status === "unverified" ? "flagged" : ""}>
                  <td className="mono">{fact.id}</td>
                  <td>
                    {editing?.id === fact.id ? (
                      <textarea rows={2} value={editing.text} onChange={(event) => setEditing({ id: fact.id, text: event.target.value })} />
                    ) : (
                      fact.text
                    )}
                  </td>
                  <td className="quote">{fact.source}</td>
                  <td>
                    <span className={`pill ${fact.status}`}>{STATUS_LABEL[fact.status] ?? fact.status}</span>
                  </td>
                  <td>
                    <div className="row">
                      {editing?.id === fact.id ? (
                        <>
                          <button className="small" disabled={busy !== null} onClick={async () => (await act("edit", { action: "edit", id: fact.id, text: editing.text })) && setEditing(null)}>
                            Save
                          </button>
                          <button className="small secondary" onClick={() => setEditing(null)}>
                            Cancel
                          </button>
                        </>
                      ) : (
                        <>
                          <button className="small secondary" disabled={busy !== null} onClick={() => setEditing({ id: fact.id, text: fact.text })}>
                            Edit
                          </button>
                          {fact.status === "unverified" && (
                            <button className="small secondary" disabled={busy !== null} onClick={() => act("accept", { action: "accept", id: fact.id })}>
                              Accept
                            </button>
                          )}
                          <button
                            className="small danger"
                            disabled={busy !== null}
                            onClick={() => window.confirm(`Delete ${fact.id}? Its ID is never reused.`) && act("delete", { action: "delete", id: fact.id })}
                          >
                            Delete
                          </button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <label htmlFor="newfact">Add a fact the resume doesn&apos;t hold (project details, STAR story material)</label>
        <div className="row" style={{ flexWrap: "nowrap" }}>
          <input id="newfact" type="text" value={newFact} onChange={(event) => setNewFact(event.target.value)} />
          <button
            className="secondary"
            disabled={!newFact.trim() || !data.bank || busy !== null}
            onClick={async () => (await act("add", { action: "add", text: newFact })) && setNewFact("")}
          >
            Add
          </button>
        </div>
      </section>
    </>
  );
}
