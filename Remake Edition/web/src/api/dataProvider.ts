import type { BaseRecord, CrudFilters, DataProvider, GetListResponse, MetaQuery } from "@refinedev/core";
import { API, call, pathOf, type Method, type Query } from "./client";

/** Refine's door to the page server. A resource is a path, also a nested one: "people/lydia/facts". */

const DEFAULT_SIZE = 20;

function queryOf(filters?: CrudFilters): Query {
  const query: Query = {};
  for (const filter of filters ?? []) {
    if ("field" in filter) query[filter.field] = filter.value;
  }
  return query;
}

/** PATCH changes a part. Some calls of the server replace the whole thing and ask for PUT: meta.method says so. */
function changeMethod(meta?: MetaQuery): Method {
  return meta?.method === "PUT" ? "PUT" : "PATCH";
}

type ListAnswer = { items?: BaseRecord[]; total?: number };

export const dataProvider = {
  getApiUrl: () => API,

  getList: async ({ resource, pagination, filters }) => {
    const paged = pagination?.mode !== "off";
    const pages = paged ? { page: pagination?.currentPage ?? 1, size: pagination?.pageSize ?? DEFAULT_SIZE } : {};
    const { items = [], total, ...rest } = await call<ListAnswer>("GET", resource, { query: { ...pages, ...queryOf(filters) } });
    // rest: what the server says about the whole list, such as how much room there is
    return { ...rest, data: items, total: total ?? items.length } as GetListResponse<never>;
  },
  getOne: async ({ resource, id }) => ({ data: await call("GET", `${resource}/${pathOf(String(id))}`) }),
  create: async ({ resource, variables }) => ({ data: await call("POST", resource, { body: variables }) }),
  update: async ({ resource, id, variables, meta }) => ({
    data: await call(changeMethod(meta), `${resource}/${pathOf(String(id))}`, { body: variables }),
  }),
  deleteOne: async ({ resource, id }) => ({ data: await call("DELETE", `${resource}/${pathOf(String(id))}`) }),
  custom: async ({ url, method, payload, query, meta }) => ({
    data: await call(method.toUpperCase() as Method, url, { query: query as Query, body: payload, within: meta?.within }),
  }),
} satisfies DataProvider;
