/** The one place that talks to the page server. */

export const API = "/living-world/api";
const ANSWER_WITHIN_MS = 15_000;
/** A model or a voice may have to start first. */
export const TEST_WITHIN_MS = 90_000;
/** No answer at all: the program is closed. */
export const NOT_RUNNING = 0;

export type Query = Record<string, string | number | boolean | undefined>;
export type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

/** Has the shape Refine expects of an error: a message and a statusCode. */
export class ApiError extends Error {
  readonly statusCode: number;

  constructor(message: string, statusCode: number) {
    super(message);
    this.name = "ApiError";
    this.statusCode = statusCode;
  }
}

/** The save being looked at (layout/world.tsx decides). null = not known yet. */
let world: string | null = null;

export function setWorld(id: string | null): void {
  world = id;
}

export const getWorld = (): string | null => world;

export function addressOf(path: string, query: Query = {}): string {
  const params = new URLSearchParams();
  const all: Query = world ? { ...query, world } : query;
  for (const [name, value] of Object.entries(all)) {
    if (value !== undefined && value !== "") params.set(name, String(value));
  }
  const text = params.toString();
  return `${API}/${path.replace(/^\/+/, "")}${text ? `?${text}` : ""}`;
}

/** Joins parts of a path. A name from the game may hold spaces or slashes. */
export function pathOf(...parts: string[]): string {
  return parts.map(encodeURIComponent).join("/");
}

type Options = { query?: Query; body?: unknown; within?: number };

/** One call. Answers the JSON, or throws an ApiError with a sentence the player can read. */
export async function call<T>(method: Method, path: string, options: Options = {}): Promise<T> {
  const answer = await send(method, path, options);
  const body = await readJson(answer);
  if (!answer.ok) throw new ApiError(errorText(body, answer.status), answer.status);
  return body as T;
}

async function send(method: Method, path: string, { query, body, within = ANSWER_WITHIN_MS }: Options): Promise<Response> {
  try {
    return await fetch(addressOf(path, query), {
      method,
      signal: AbortSignal.timeout(within),
      ...(method === "GET" ? {} : { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body ?? {}) }),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiError("Mantella took too long to answer.", 504);
    }
    throw new ApiError("Mantella is not running.", NOT_RUNNING);
  }
}

async function readJson(answer: Response): Promise<unknown> {
  const text = await answer.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    // Not our server's words, for example the error page of something in between
    throw new ApiError(`Mantella sent something this page cannot read (${answer.status}).`, answer.status || 502);
  }
}

function errorText(body: unknown, status: number): string {
  if (body && typeof body === "object" && "error" in body && typeof body.error === "string") return body.error;
  return `Mantella could not do that (${status}).`;
}
