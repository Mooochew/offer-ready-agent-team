import { json } from "@/lib/http";
import { teamStatus } from "@/lib/team";

export const dynamic = "force-dynamic";

export async function GET() {
  return json(await teamStatus());
}
