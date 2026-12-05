import Link from "next/link";

import { listJobs } from "@/lib/files";

export const dynamic = "force-dynamic";

export default async function CompareIndex() {
  const jobs = await listJobs();
  return (
    <>
      <h1>Compare</h1>
      <p className="subtitle">Team vs. single-prompt baselines, per job. Pick a job.</p>
      <section className="panel">
        {jobs.length === 0 ? (
          <p className="muted">
            No jobs yet. Start one on the <Link href="/jobs/new">New job</Link> page.
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Job</th>
                <th>Status</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.slug}>
                  <td>
                    <Link href={`/compare/${job.slug}`}>
                      {job.role || job.slug} {job.company && <span className="muted">at {job.company}</span>}
                    </Link>
                  </td>
                  <td>
                    <span className={`pill ${job.status}`}>{job.status}</span>
                  </td>
                  <td className="mono">{job.created?.replace("T", " ") ?? ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
