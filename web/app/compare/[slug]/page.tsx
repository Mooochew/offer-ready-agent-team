import Link from "next/link";

export default async function ComparePage(props: PageProps<"/compare/[slug]">) {
  const { slug } = await props.params;
  return (
    <>
      <h1>Compare</h1>
      <p className="subtitle">
        Job <span className="mono">{slug}</span> · <Link href={`/jobs/${slug}`}>back to the job</Link>
      </p>
      <ComingInPhase6 />
    </>
  );
}

function ComingInPhase6() {
  return (
    <section className="panel">
      <h2>Arrives in Phase 6</h2>
      <ul>
        <li>Run buttons for the single-prompt baselines (OpenAI and Claude, 2 runs each), evaluation and judging, with live status.</li>
        <li>A metrics table: citation coverage, unsupported claims (two judge families), keyword coverage, limits, own-test pass rate, rubric and process stats.</li>
        <li>Side-by-side deliverables with unsupported claim units highlighted.</li>
        <li>The 10 + 10 human-check form, and a methodology box stating the limitations.</li>
      </ul>
    </section>
  );
}
