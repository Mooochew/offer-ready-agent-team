import Link from "next/link";

export default function CompareIndex() {
  return (
    <>
      <h1>Compare</h1>
      <p className="subtitle">Team vs. single-prompt baseline, per job. Pick a job from the <Link href="/jobs">Jobs list</Link>.</p>
      <section className="panel">
        <p className="muted">Baselines, evaluation and judging arrive in Phase 6.</p>
      </section>
    </>
  );
}
