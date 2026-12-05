import CompareView from "./CompareView";

export default async function ComparePage(props: PageProps<"/compare/[slug]">) {
  const { slug } = await props.params;
  return <CompareView slug={slug} />;
}
