import { useCustom, useList, type BaseRecord } from "@refinedev/core";
import { ApiError, NOT_RUNNING, type Query } from "./client";
import type { Listing, Model, Setting, State, Switch } from "./types";

const STATE_EVERY_MS = 5_000;
const MAX_TRIES = 2;
const ASK_MODELS_AGAIN_MS = 10 * 60_000;

/** What every page needs to know of a request. */
export type Loading<T> = { data: T | undefined; error: ApiError | null; loading: boolean; again: () => void };

/** Tries again only when waiting can help: too many calls, or the server failed. */
export function shouldRetry(failures: number, error: unknown): boolean {
  if (failures >= MAX_TRIES || !(error instanceof ApiError)) return false;
  return error.statusCode === 429 || error.statusCode >= 500;
}

type AskOptions = { query?: Query; every?: number; enabled?: boolean; keepFor?: number };

/** GET one thing. */
export function useAsk<T>(url: string, { query, every, enabled = true, keepFor }: AskOptions = {}): Loading<T> {
  const { query: request } = useCustom<BaseRecord, ApiError>({
    url,
    method: "get",
    config: { query },
    queryOptions: { refetchInterval: every ?? false, refetchIntervalInBackground: false, enabled, ...(keepFor ? { staleTime: keepFor } : {}) },
  });
  return { data: request.data?.data as T | undefined, error: request.error, loading: request.isLoading, again: () => void request.refetch() };
}

export type Pages<T> = Loading<T[]> & { total: number; extra: { used?: number; room?: number } };

/** GET one page of a list. */
export function usePages<T extends BaseRecord>(resource: string, page: number, size: number, query: Record<string, string> = {}, enabled = true): Pages<T> {
  const { query: request, result } = useList<T, ApiError>({
    resource,
    pagination: { currentPage: page, pageSize: size },
    filters: Object.entries(query).map(([field, value]) => ({ field, operator: "eq" as const, value })),
    queryOptions: { enabled, placeholderData: (before) => before },
  });
  return {
    data: request.data ? result.data : undefined,
    error: request.error,
    loading: request.isLoading,
    again: () => void request.refetch(),
    total: result.total ?? 0,
    extra: { used: result.used, room: result.room },
  };
}

export const useWorldState = (): Loading<State> => useAsk<State>("state", { every: STATE_EVERY_MS });
/** Every setting of Mantella, also those it keeps off its own page (marked hidden). */
export const useSettings = (enabled = true): Loading<Listing<Setting>> => useAsk<Listing<Setting>>("settings", { enabled, query: { hidden: "true" } });
export const useSwitches = (): Loading<Listing<Switch>> => useAsk<Listing<Switch>>("switches");
export const useModels = (service: string, enabled = true): Loading<Listing<Model>> =>
  useAsk<Listing<Model>>("models", { query: { service }, enabled: enabled && service !== "", keepFor: ASK_MODELS_AGAIN_MS });

/** The setting with this id, or undefined while loading or when this version of Mantella lacks it. */
export function useSetting(id: string): Setting | undefined {
  return useSettings().data?.items.find((setting) => setting.id === id);
}

export const isClosed = (error: ApiError | null): boolean => error?.statusCode === NOT_RUNNING;
