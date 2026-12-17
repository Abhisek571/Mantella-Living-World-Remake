import type { IncomingMessage } from "node:http";
import type { Plugin } from "vite";
import { createMock, Sound } from "./mock.ts";

const API = "/living-world/api/";

async function bodyOf(request: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  for await (const chunk of request) chunks.push(chunk as Buffer);
  const text = Buffer.concat(chunks).toString("utf8");
  return text ? (JSON.parse(text) as Record<string, unknown>) : {};
}

/** Puts the made-up save behind the dev server, so the page runs without Mantella. */
export function mockPlugin(): Plugin {
  const mock = createMock();
  return {
    name: "living-world-mock",
    apply: "serve",
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        if (!request.url?.startsWith(API)) return next();
        const url = new URL(request.url, "http://localhost");
        void bodyOf(request).then((body) => {
          const { status, body: answer } = mock.answer({ method: request.method ?? "GET", path: url.pathname.slice(API.length), query: url.searchParams, body });
          if (answer instanceof Sound) response.writeHead(status, { "Content-Type": "audio/wav" }).end(Buffer.from(answer.bytes));
          else response.writeHead(status, { "Content-Type": "application/json" }).end(JSON.stringify(answer));
        }, next);
      });
    },
  };
}
