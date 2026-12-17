import { vi } from "vitest";
import { API } from "../src/api/client";
import { createMock, type Answer, type Asked } from "../dev/mock.ts";

/** Puts the made-up page server behind fetch, and remembers what was asked. */
export function startServer() {
  const mock = createMock();
  const asked: Asked[] = [];
  let special: ((asked: Asked) => Answer | "closed" | undefined) | null = null;

  vi.stubGlobal("fetch", (address: string, options: RequestInit = {}) => {
    const url = new URL(address, "http://localhost");
    const body = options.body ? (JSON.parse(String(options.body)) as Record<string, unknown>) : {};
    const one: Asked = { method: options.method ?? "GET", path: url.pathname.slice(API.length + 1), query: url.searchParams, body };
    asked.push(one);
    const answer = special?.(one) ?? mock.answer(one);
    if (answer === "closed") return Promise.reject(new TypeError("Failed to fetch"));
    return Promise.resolve(new Response(JSON.stringify(answer.body), { status: answer.status }));
  });
  return {
    ...mock,
    changes: () => asked.filter(({ method }) => method !== "GET").map(({ method, path, body }) => ({ method, path, body })),
    asked,
    /** Answers some calls another way: an error, or "closed" for a program that does not run. null = back to normal. */
    when: (next: typeof special) => { special = next; },
  };
}
