// Small helpers so every route answers errors the same way.
import { PathError } from "./paths";

export function json(data: unknown, status = 200): Response {
  return Response.json(data, { status });
}

export function errorResponse(error: unknown): Response {
  if (error instanceof PathError) {
    return json({ error: error.message }, error.status);
  }
  const message = error instanceof Error ? error.message : String(error);
  return json({ error: message }, 500);
}

export async function readJsonBody(request: Request): Promise<Record<string, unknown>> {
  try {
    const body = await request.json();
    return body && typeof body === "object" ? (body as Record<string, unknown>) : {};
  } catch {
    throw new PathError("request body must be JSON");
  }
}

export function text(value: unknown, field: string, maxLength = 200_000): string {
  if (typeof value !== "string") {
    throw new PathError(`${field} must be text`);
  }
  if (value.length > maxLength) {
    throw new PathError(`${field} is too long`);
  }
  return value;
}
