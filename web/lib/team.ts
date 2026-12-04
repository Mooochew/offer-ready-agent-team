// Team online status, via scripts/team_status.py so every Herdr call goes through herdr_client.py.
import { runJson } from "./py";

export type TeamStatus = {
  online: boolean;
  reason: string;
  backend?: string;
  panes: Record<string, { pane_id: string; kind: string; status: string }>;
};

export async function teamStatus(): Promise<TeamStatus> {
  try {
    return await runJson<TeamStatus>("scripts/team_status.py", [], 20_000);
  } catch (error) {
    return { online: false, reason: `status check failed: ${(error as Error).message}`, panes: {} };
  }
}
