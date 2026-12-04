"use client";

import { usePoll } from "@/lib/usePoll";

type Team = { online: boolean; reason: string; backend?: string };

export default function TeamBadge() {
  const { data } = usePoll<Team>("/api/team/status", 5000);
  if (!data) return <span className="pill">Team …</span>;
  return (
    <span className={`pill ${data.online ? "online" : "offline"}`} title={data.reason || data.backend || ""}>
      Team {data.online ? "online" : "offline"}
    </span>
  );
}
