"use client";

import { Marked } from "marked";
import { useMemo } from "react";

// Raw HTML inside agent-written markdown is dropped, so files can't inject markup into the app.
const renderer = new Marked({ gfm: true, breaks: false });
renderer.use({ renderer: { html: () => "" } });

export default function Markdown({ source }: { source: string }) {
  const html = useMemo(() => renderer.parse(source, { async: false }) as string, [source]);
  return <div className="markdown" dangerouslySetInnerHTML={{ __html: html }} />;
}
