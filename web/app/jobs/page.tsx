"use client";

import Link from "next/link";

import { usePoll } from "@/lib/usePoll";

type Job = { slug: string; status: string; mode: string; company: string; role: string; created: string | null; rounds: number };
type JobsInfo = { jobs: Job[]; active: string | null };

export default function JobsPage() {
  const { data, error } = usePoll<JobsInfo>("/api/jobs", 5000);

  return (
    <>
      <h1>Jobs</h1>
      <p className="subtitle">Every job keeps its own folder, so old runs stay intact.</p>
      {error && <div className="notice error">{error}</div>}
      <section className="panel">
        {!data ? (
          <p className="muted">Loading…</p>
        ) : data.jobs.length === 0 ? (
          <p className="muted">
            No jobs yet. <Link href="/jobs/new">Start one.</Link>
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Job</th>
                <th>Company</th>
                <th>Role</th>
                <th>Date</th>
                <th>Mode</th>
                <th>Status</th>
                <th>Rounds</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.jobs.map((job) => (
                <tr key={job.slug}>
                  <td className="mono">
                    <Link href={`/jobs/${job.slug}`}>{job.slug}</Link>
                  </td>
                  <td>{job.company}</td>
                  <td>{job.role}</td>
                  <td>{job.created?.slice(0, 10)}</td>
                  <td>{job.mode}</td>
                  <td>
                    <span className={`pill ${job.status}`}>{job.status}</span>
                  </td>
                  <td>{job.rounds}</td>
                  <td>
                    <Link href={`/compare/${job.slug}`}>Compare</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
