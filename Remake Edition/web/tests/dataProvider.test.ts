import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, setWorld } from "../src/api/client";
import { dataProvider } from "../src/api/dataProvider";
import { shouldRetry } from "../src/api/hooks";

const fetched = vi.fn<(address: string, options: RequestInit) => Promise<Response>>();
const answer = (body: unknown, status = 200) => fetched.mockResolvedValue(new Response(typeof body === "string" ? body : JSON.stringify(body), { status }));
const lastCall = () => {
  const [address, options] = fetched.mock.lastCall!;
  return { address, method: options.method, body: options.body, headers: options.headers };
};

beforeEach(() => {
  fetched.mockReset();
  vi.stubGlobal("fetch", fetched);
});

describe("lists", () => {
  it("asks for a page with the filter, and keeps what the server says about the whole list", async () => {
    answer({ items: [{ id: "a" }], total: 42, used: 90, room: 400 });
    const list = await dataProvider.getList({ resource: "people/lydia/memories", pagination: { currentPage: 2, pageSize: 5 }, filters: [{ field: "q", operator: "eq", value: "troll & ring" }] });
    expect(lastCall().address).toBe("/living-world/api/people/lydia/memories?page=2&size=5&q=troll+%26+ring");
    expect(list).toEqual({ data: [{ id: "a" }], total: 42, used: 90, room: 400 });
  });

  it("counts the items itself when the server gives no total", async () => {
    answer({ items: [{ id: "a" }, { id: "b" }] });
    expect((await dataProvider.getList({ resource: "lore" })).total).toBe(2);
  });

  it("names the picked character in every call", async () => {
    setWorld("dova 2");
    answer({ items: [] });
    await dataProvider.getList({ resource: "news", pagination: { mode: "off" } });
    expect(lastCall().address).toBe("/living-world/api/news?world=dova+2");
  });
});

describe("changes", () => {
  it("sends JSON and keeps strange names in one part of the address", async () => {
    answer({});
    await dataProvider.update({ resource: "people", id: "J'zargo / student", variables: { hidden: true } });
    expect(lastCall()).toEqual({
      address: "/living-world/api/people/J'zargo%20%2F%20student", method: "PATCH", body: '{"hidden":true}', headers: { "Content-Type": "application/json" },
    });
  });

  it("replaces the whole thing when asked to", async () => {
    answer({});
    await dataProvider.update({ resource: "settings", id: "port", variables: { value: 5000 }, meta: { method: "PUT" } });
    expect(lastCall().method).toBe("PUT");
  });
});

describe("errors", () => {
  it("passes on the sentence of the server", async () => {
    answer({ error: "There is no person like that." }, 404);
    await expect(dataProvider.getOne({ resource: "people", id: "x" })).rejects.toMatchObject({ message: "There is no person like that.", statusCode: 404 });
  });

  it("says so when the answer is not from our server", async () => {
    answer("<html>Bad gateway</html>", 502);
    await expect(dataProvider.getOne({ resource: "people", id: "x" })).rejects.toMatchObject({ statusCode: 502 });
  });

  it("says that Mantella is closed when nothing answers", async () => {
    fetched.mockRejectedValue(new TypeError("Failed to fetch"));
    await expect(dataProvider.getOne({ resource: "people", id: "x" })).rejects.toMatchObject({ message: "Mantella is not running.", statusCode: 0 });
  });

  it("says that it took too long", async () => {
    fetched.mockRejectedValue(new DOMException("timed out", "TimeoutError"));
    await expect(dataProvider.getOne({ resource: "people", id: "x" })).rejects.toMatchObject({ statusCode: 504 });
  });

  it("tries again only when waiting can help", () => {
    expect(shouldRetry(0, new ApiError("busy", 429))).toBe(true);
    expect(shouldRetry(0, new ApiError("broken", 500))).toBe(true);
    expect(shouldRetry(0, new ApiError("wrong", 400))).toBe(false);
    expect(shouldRetry(0, new ApiError("closed", 0))).toBe(false);
    expect(shouldRetry(2, new ApiError("broken", 500))).toBe(false);
  });
});
