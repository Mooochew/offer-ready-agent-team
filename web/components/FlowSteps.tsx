"use client";

import Link from "next/link";

import { usePoll } from "@/lib/usePoll";

type JobsInfo = {
  active: string | null;
  canStart: boolean;
  reasons: string[];
  jobs: { slug: string; status: string }[];
  team?: { online: boolean; reason: string };
};
type ProfileInfo = { approval?: { approved?: boolean } };

type StepState = "done" | "current" | "todo";
type Step = { title: string; detail: string; href: string | null; state: StepState };

/** The whole flow, one row: where you are and what comes next. Every state is read live from the APIs. */
export function useFlow(): { steps: Step[]; latest: string | null } {
  const { data: jobs } = usePoll<JobsInfo>("/api/jobs", 5000);
  const { data: profile } = usePoll<ProfileInfo>("/api/profile", 15000);

  const profileDone = Boolean(profile?.approval?.approved);
  const teamOnline = Boolean(jobs?.team?.online);
  const latestJob = jobs?.active ? jobs.jobs.find((job) => job.slug === jobs.active) : jobs?.jobs[0];
  const latest = latestJob?.slug ?? null;
  const running = Boolean(jobs?.active);
  const finished = !running && latestJob?.status === "done";

  const steps: Step[] = [
    {
      title: "Profile",
      detail: "Resume in, fact bank approved",
      href: "/profile",
      state: profileDone ? "done" : "current",
    },
    {
      title: "Team in Herdr",
      detail: teamOnline ? "Six agents online" : "Launch the agents",
      href: null,
      state: teamOnline ? "done" : profileDone ? "current" : "todo",
    },
    {
      title: "New job",
      detail: "Posting + keywords, Start",
      href: "/jobs/new",
      state: running || finished ? "done" : profileDone && teamOnline ? "current" : "todo",
    },
    {
      title: "Team at work",
      detail: "Tasks, reviews, revisions",
      href: latest ? `/jobs/${latest}` : null,
      state: running ? "current" : finished ? "done" : "todo",
    },
    {
      title: "Package",
      detail: "Final files and DOCX",
      href: latest ? `/jobs/${latest}` : null,
      state: finished ? "done" : "todo",
    },
    {
      title: "Compare",
      detail: "Team vs one prompt",
      href: latest ? `/compare/${latest}` : "/compare",
      state: finished ? "current" : "todo",
    },
  ];
  return { steps, latest };
}

const MARK: Record<StepState, string> = { done: "✓", current: "→", todo: "" };

export default function FlowSteps() {
  const { steps } = useFlow();
  return (
    <ol className="flow" aria-label="Overall flow">
      {steps.map((step, index) => {
        const body = (
          <>
            <span className="flow-number">{MARK[step.state] || index + 1}</span>
            <span className="flow-text">
              <strong>{step.title}</strong>
              <span>{step.detail}</span>
            </span>
          </>
        );
        return (
          <li key={step.title} className={`flow-step ${step.state}`} aria-current={step.state === "current" ? "step" : undefined}>
            {step.href ? <Link href={step.href}>{body}</Link> : <div>{body}</div>}
          </li>
        );
      })}
    </ol>
  );
}
