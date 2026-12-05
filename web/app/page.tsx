"use client";

import Link from "next/link";

import { usePoll } from "@/lib/usePoll";

type Pane = { kind?: string; status?: string };
type JobsInfo = {
  active: string | null;
  canStart: boolean;
  reasons: string[];
  jobs: { slug: string; status: string }[];
  team?: { online: boolean; reason: string; backend?: string; panes?: Record<string, Pane> };
};

const AGENTS = [
  { role: "manager", name: "Career Manager", tool: "Claude Code", job: "Splits the job into tasks, routes reviews, assembles the package. The only agent you talk to." },
  { role: "analyst", name: "Job Analyst", tool: "Codex", job: "Maps every posting requirement to the client's facts, or marks it a gap." },
  { role: "writer", name: "Application Writer", tool: "Claude Code", job: "Resume, cover letter, outreach, STAR answers; every claim cites a fact." },
  { role: "coach", name: "Interview Coach", tool: "Codex", job: "Python practice problems with solutions and tests, questions, cheat sheet." },
  { role: "hiring_manager", name: "Hiring Manager", tool: "Codex", job: "Checks every claim against its facts. PASS, or REVISE with numbered fixes." },
  { role: "code_qa", name: "Code QA", tool: "Claude Code", job: "Writes its own edge tests, runs everything. PASS, or REVISE with failing tests." },
];


function statusClass(status: string | undefined) {
  return `pill ${status ?? ""}`;
}

export default function Home() {
  const { data } = usePoll<JobsInfo>("/api/jobs", 5000);
  const panes = data?.team?.panes ?? {};

  return (
    <>
      <h1>Offer Ready</h1>
      <p className="subtitle">A one-person career agency: you are the boss, six AI agents do the work, and the result is tested against a single prompt to a single AI.</p>

      <section className="panel now">
        <h2>Now</h2>
        {!data ? (
          <p className="muted">Loading…</p>
        ) : data.active ? (
          <p>
            A job is running: <Link href={`/jobs/${data.active}`} className="mono">{data.active}</Link>. Watch it on the Job page or in the Herdr app.
          </p>
        ) : data.canStart ? (
          <p>
            Ready for a job. <Link href="/jobs/new">Start a new job →</Link>
          </p>
        ) : (
          <>
            <p>Before a job can start:</p>
            <ul className="checklist">
              {data.reasons.map((reason) => (
                <li key={reason} className="no">{reason}</li>
              ))}
            </ul>
          </>
        )}
      </section>

      <section className="panel">
        <h2>The team {data?.team?.online ? <span className="pill online">online</span> : <span className="pill offline">offline</span>}</h2>
        {data && !data.team?.online && (
          <p className="muted">
            The agents are not running. In a terminal at the repo root: <span className="mono">.venv/Scripts/python scripts/launch.py</span>, then open the Herdr app.
          </p>
        )}
        <table>
          <thead>
            <tr>
              <th>Agent</th>
              <th>Tool</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {AGENTS.map((agent) => {
              const pane = panes[agent.role];
              return (
                <tr key={agent.role}>
                  <td>
                    <strong>{agent.name}</strong>
                    <div className="muted small">{agent.job}</div>
                  </td>
                  <td>{agent.tool}</td>
                  <td>
                    <span className={statusClass(pane?.status)}>{pane ? `${pane.status ?? "?"}${pane.kind === "fake" ? " (fake)" : ""}` : "not launched"}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </>
  );
}
