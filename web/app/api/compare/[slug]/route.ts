import { json } from "@/lib/http";

export const dynamic = "force-dynamic";

const NOT_YET = { error: "The Compare page arrives in Phase 6 (baselines, evaluation, judges, human check)." };

export async function GET() {
  return json(NOT_YET, 501);
}

export async function POST() {
  return json(NOT_YET, 501);
}
