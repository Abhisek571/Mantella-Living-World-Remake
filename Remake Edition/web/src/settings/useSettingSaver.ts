import { useDataProvider } from "@refinedev/core";
import type { Setting, SettingValue } from "../api/types";
import { useSave } from "../save/SaveProvider";
import { useSaved } from "../save/useSaved";

/** Saves one setting as soon as it changes. */
export function useSettingSaver(setting: Setting) {
  const provider = useDataProvider()();
  return useSaved<SettingValue>(setting.value, setting.name, (value) =>
    provider.update({ resource: "settings", id: setting.id, variables: { value }, meta: { method: "PUT" } }));
}

export type Values = Record<string, SettingValue>;

/** Saves several settings as one change, with one Undo. `before` are the values to go back to. */
export function useManySettings() {
  const provider = useDataProvider()();
  const save = useSave();
  const write = (values: Values) => provider.custom!({ url: "settings", method: "patch", payload: { values } });
  return (what: string, next: Values, before: Values) => save({ what, run: () => write(next), undo: () => write(before) });
}
