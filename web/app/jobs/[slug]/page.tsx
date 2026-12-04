import JobView from "./JobView";

export default async function JobPage(props: PageProps<"/jobs/[slug]">) {
  const { slug } = await props.params;
  return <JobView slug={slug} />;
}
