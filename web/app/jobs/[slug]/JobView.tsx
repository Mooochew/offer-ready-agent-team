"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import Markdown from "@/components/Markdown";
import { postJson, usePoll } from "@/lib/usePoll";

type Task = { id: string; role: string; title: string; status: string; round: number; started: string | null; finished: string | null };
type Review = { id: string; file: string; round: number; reviews: string; verdict: "PASS" | "REVISE" | null; issues: string[]; revisionTask: string | null };
type Job = {
  slug: string;
  state: { status?: string; created?: string; finished?: string };
  request: { mode?: string; company?: string; role?: string };
  tasks: Task[];
  reviews: Review[];
  log: string[];
  gaps: string[];
  final: string[];
  outputs: string[];
  agents: Record<string, string>;
};
type TestResults = { problems: { problem: string; passed: boolean; summary: string }[]; pass_rate: number | null };

const ROLE_LABEL: Record<string, string> = {
  manager: "Career Manager",
  analyst: "Job Analyst",
  writer: "Application Writer",
  coach: "Interview Coach",
  hiring_manager: "Hiring Manager",
  code_qa: "Code QA",
};

const DELIVERABLES = ["resume.md", "cover_letter.md", "outreach.md", "star_answers.md"];

function fileUrl(slug: string, path: string, inline = false) {
  return `/api/jobs/${slug}/file?path=${encodeURIComponent(path)}${inline ? "&inline=1" : ""}`;
}

function time(value: string | null) {
  return value ? value.slice(11, 19) : "";
}

type StageState = "done" | "current" | "blocked" | "todo" | "skipped";
type Stage = { title: string; who: string; state: StageState; note: string };

function stageState(tasks: Task[], jobFinished: boolean): StageState {
  if (tasks.length === 0) return jobFinished ? "skipped" : "todo";
  if (tasks.some((task) => task.status === "blocked")) return "blocked";
  if (tasks.every((task) => task.status === "done" || task.status === "cancelled")) return "done";
  return "current";
}

/** Where the job is, stage by stage, read from the task board. */
function Pipeline({ job, status }: { job: Job; status: string }) {
  const byId = (pattern: RegExp) => job.tasks.filter((task) => pattern.test(task.id));
  const finished = status === "done";
  const revisions = byId(/r\d$/);
  const revise = job.reviews.filter((review) => review.verdict === "REVISE").length;
  const stages: Stage[] = [
    { title: "Plan", who: "Career Manager", state: job.tasks.length > 0 ? "done" : status === "active" ? "current" : "todo", note: "writes a task file per agent" },
    { title: "Map the posting", who: "Job Analyst", state: stageState(byId(/^T01$/), false), note: "requirements → facts or gaps" },
    { title: "Draft", who: "Writer + Coach", state: stageState(byId(/^T0[23]$/), false), note: "application and prep pack, in parallel" },
    { title: "Review", who: "Hiring Manager + Code QA", state: stageState(byId(/^T0[45]$/), false), note: "PASS or REVISE with numbered fixes" },
    {
      title: "Revise",
      who: "authors, then reviewers again",
      state: stageState(revisions, finished),
      note: revisions.length ? `${revise} REVISE verdict(s), ${revisions.length} revision task(s)` : finished ? "not needed: passed first time" : "only if a review says REVISE",
    },
    { title: "Package", who: "Career Manager", state: finished ? "done" : status === "cancelled" ? "skipped" : "todo", note: "final files + DOCX" },
  ];
  return (
    <ol className="pipeline" aria-label="Job progress">
      {stages.map((stage) => (
        <li key={stage.title} className={`stage ${stage.state}`}>
          <strong>{stage.title}</strong>
          <span>{stage.who}</span>
          <span className="muted small">{stage.note}</span>
        </li>
      ))}
    </ol>
  );
}

function Board({ job }: { job: Job }) {
  return (
    <section className="panel">
      <h2>Task board</h2>
      {job.tasks.length === 0 ? (
        <p className="muted">Waiting for the Career Manager to create T01…</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Task</th>
              <th>Agent</th>
              <th>Title</th>
              <th>Status</th>
              <th>Started</th>
              <th>Finished</th>
            </tr>
          </thead>
          <tbody>
            {job.tasks.map((task) => (
              <tr key={task.id}>
                <td className="mono">{task.id}</td>
                <td>
                  {ROLE_LABEL[task.role] ?? task.role}
                  {job.agents[task.role] && <span className="muted"> · {job.agents[task.role]}</span>}
                </td>
                <td>{task.title}</td>
                <td>
                  <span className={`pill ${task.status}`}>{task.status.replace("_", " ")}</span>
                </td>
                <td className="mono">{time(task.started)}</td>
                <td className="mono">{time(task.finished)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {Object.keys(job.agents).length > 0 && (
        <div className="row" style={{ marginTop: "0.75rem" }}>
          {Object.entries(job.agents).map(([role, status]) => (
            <span key={role} className={`pill ${status}`} title={ROLE_LABEL[role]}>
              {ROLE_LABEL[role] ?? role}: {status}
            </span>
          ))}
        </div>
      )}
    </section>
  );
}

function ReviewTimeline({ job }: { job: Job }) {
  const tracks = [
    { label: "Writing: Hiring Manager reviews the Application Writer", prefix: "T04" },
    { label: "Code: Code QA reviews the Interview Coach", prefix: "T05" },
  ];
  return (
    <section className="panel">
      <h2>Review loop</h2>
      {tracks.map((track) => {
        const reviews = job.reviews.filter((review) => review.id.startsWith(track.prefix));
        return (
          <div key={track.prefix} style={{ marginBottom: "1rem" }}>
            <h3>{track.label}</h3>
            {reviews.length === 0 ? (
              <p className="muted">No review yet.</p>
            ) : (
              <ul className="timeline">
                {reviews.map((review) => (
                  <li key={review.id} className={review.verdict ?? ""}>
                    <div className="row">
                      <strong>Round {review.round}</strong>
                      <span className="mono">{review.id}</span>
                      <span className="muted">reviewed {review.reviews}</span>
                      <span className={`pill ${review.verdict ?? ""}`}>{review.verdict ?? "no verdict"}</span>
                      <a href={fileUrl(job.slug, review.file, true)} target="_blank" rel="noreferrer">
                        open
                      </a>
                    </div>
                    {review.verdict === "REVISE" && review.issues.length > 0 && (
                      <ol>
                        {review.issues.map((issue, index) => (
                          <li key={index}>{issue}</li>
                        ))}
                      </ol>
                    )}
                    {review.revisionTask && (
                      <div className="muted">
                        → revision task <span className="mono">{review.revisionTask}</span>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        );
      })}
    </section>
  );
}

function Deliverables({ job }: { job: Job }) {
  const available = DELIVERABLES.filter((name) => job.final.includes(`final/${name}`));
  const tabs = [...available, "prep", "tests"];
  const [tab, setTab] = useState(tabs[0]);
  const [content, setContent] = useState<string>("");
  const [tests, setTests] = useState<TestResults | null>(null);
  const [testsError, setTestsError] = useState<string | null>(null);

  useEffect(() => {
    if (!DELIVERABLES.includes(tab)) return;
    let cancelled = false;
    fetch(fileUrl(job.slug, `final/${tab}`, true))
      .then((response) => response.text())
      .then((value) => !cancelled && setContent(value));
    return () => {
      cancelled = true;
    };
  }, [tab, job.slug]);

  useEffect(() => {
    if (tab !== "tests" || tests) return;
    fetch(`/api/jobs/${job.slug}/tests`)
      .then(async (response) => {
        const body = await response.json();
        if (response.ok) setTests(body);
        else setTestsError(body.error ?? "could not run tests");
      })
      .catch((error) => setTestsError(String(error)));
  }, [tab, tests, job.slug]);

  const prepFiles = job.final.filter((file) => file.startsWith("final/prep/"));
  return (
    <section className="panel">
      <h2>Package</h2>
      <div className="tabs">
        {tabs.map((name) => (
          <button key={name} className={tab === name ? "active" : ""} onClick={() => setTab(name)}>
            {name === "prep" ? "Prep pack" : name === "tests" ? "Test results" : name.replace(".md", "").replace("_", " ")}
          </button>
        ))}
      </div>
      {DELIVERABLES.includes(tab) && (
        <>
          <div className="row" style={{ marginBottom: "0.75rem" }}>
            <a className="button secondary" href={fileUrl(job.slug, `final/${tab}`)}>
              Download MD
            </a>
            {job.final.includes(`final/${tab.replace(".md", ".docx")}`) && (
              <a className="button" href={fileUrl(job.slug, `final/${tab.replace(".md", ".docx")}`)}>
                Download DOCX
              </a>
            )}
          </div>
          <Markdown source={content} />
        </>
      )}
      {tab === "prep" && (
        <ul>
          {prepFiles.map((file) => (
            <li key={file}>
              <a href={fileUrl(job.slug, file, true)} target="_blank" rel="noreferrer" className="mono">
                {file.replace("final/prep/", "")}
              </a>
            </li>
          ))}
        </ul>
      )}
      {tab === "tests" &&
        (testsError ? (
          <div className="notice error">{testsError}</div>
        ) : !tests ? (
          <p className="muted">Running the Coach&apos;s tests…</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Problem</th>
                <th>Result</th>
                <th>pytest</th>
              </tr>
            </thead>
            <tbody>
              {tests.problems.map((problem) => (
                <tr key={problem.problem}>
                  <td className="mono">{problem.problem}</td>
                  <td>
                    <span className={`pill ${problem.passed ? "ok" : "failed"}`}>{problem.passed ? "pass" : "fail"}</span>
                  </td>
                  <td className="mono">{problem.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ))}
    </section>
  );
}

export default function JobView({ slug }: { slug: string }) {
  const [finished, setFinished] = useState(false);
  const { data: job, error, refresh } = usePoll<Job>(`/api/jobs/${slug}`, 2000, !finished);
  const [cancelling, setCancelling] = useState(false);
  const status = job?.state.status ?? "active";
  const live = !finished;

  // Stop polling once the job is done or cancelled (adjusting state during render, not in an effect).
  if (job && status !== "active" && !finished) setFinished(true);

  async function cancel() {
    if (!window.confirm("Cancel this job? Open tasks are marked cancelled and the team stops working on it.")) return;
    setCancelling(true);
    await postJson(`/api/jobs/${slug}/cancel`, {});
    setCancelling(false);
    await refresh();
  }

  if (error && !job) return <div className="notice error">{error}</div>;
  if (!job) return <p className="muted">Loading…</p>;

  return (
    <>
      <div className="row spread">
        <div>
          <h1>
            {job.request.role} <span className="muted">at</span> {job.request.company}
          </h1>
          <p className="subtitle">
            <span className="mono">{slug}</span> · {job.request.mode} mode · <span className={`pill ${status}`}>{status}</span>
            {live && <span className="muted"> · live</span>}
          </p>
        </div>
        <div className="row">
          <Link className="button secondary" href={`/compare/${slug}`}>
            Compare
          </Link>
          {status === "active" && (
            <button className="danger" onClick={cancel} disabled={cancelling}>
              {cancelling ? "Cancelling…" : "Cancel job"}
            </button>
          )}
        </div>
      </div>

      {job.tasks.some((task) => task.status === "blocked") && (
        <div className="notice error">A task is blocked: the Manager closes its track and ships it with the reason under Known issues in the summary.</div>
      )}

      <Pipeline job={job} status={status} />

      <div className="grid-job">
        <div>
          <Board job={job} />
          {status === "done" && <Deliverables job={job} />}
        </div>
        <div>
          <ReviewTimeline job={job} />
          <section className="panel">
            <h2>Gaps</h2>
            {job.gaps.length === 0 ? (
              <p className="muted">No gaps logged.</p>
            ) : (
              <>
                <p className="muted">Things the posting wants that your fact bank doesn&apos;t support. Add facts on the Profile page if they&apos;re true.</p>
                <ul>
                  {job.gaps.map((gap) => (
                    <li key={gap}>{gap}</li>
                  ))}
                </ul>
              </>
            )}
          </section>
          <section className="panel">
            <h2>Log</h2>
            <div className="log">{job.log.slice().reverse().join("\n")}</div>
          </section>
        </div>
      </div>
    </>
  );
}
