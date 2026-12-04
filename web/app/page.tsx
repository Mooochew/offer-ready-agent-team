"use client";

import Link from "next/link";

import { usePoll } from "@/lib/usePoll";

type JobsInfo = { active: string | null; canStart: boolean; reasons: string[]; jobs: { slug: string; status: string }[] };

export default function Home() {
  const { data } = usePoll<JobsInfo>("/api/jobs", 5000);
  return (
    <>
      <h1>Offer Ready</h1>
      <p className="subtitle">Upload your resume once, paste any job, and a six-agent team tailors everything, then gets tested against one prompt.</p>
      <div className="grid2">
        <section className="panel">
          <h2>Now</h2>
          {!data ? (
            <p className="muted">Loading…</p>
          ) : data.active ? (
            <p>
              Running: <Link href={`/jobs/${data.active}`} className="mono">{data.active}</Link>
            </p>
          ) : data.canStart ? (
            <p>
              Ready. <Link href="/jobs/new">Start a new job.</Link>
            </p>
          ) : (
            <ul className="muted">
              {data.reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          )}
        </section>
        <section className="panel">
          <h2>Steps</h2>
          <ol>
            <li><Link href="/profile">Profile</Link>: upload your resume, fix and approve the fact bank.</li>
            <li>Launch the team in a terminal: <span className="mono">python scripts/launch.py</span>.</li>
            <li><Link href="/jobs/new">New job</Link>: paste a posting, edit the keywords, Start.</li>
            <li>Watch the Job page, then download the package.</li>
          </ol>
          <p className="muted">{data ? `${data.jobs.length} job(s) so far.` : ""}</p>
        </section>
      </div>
    </>
  );
}
