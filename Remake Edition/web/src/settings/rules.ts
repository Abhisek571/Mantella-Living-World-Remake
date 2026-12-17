import type { Setting, SettingValue } from "../api/types";

/** What a setting takes, apart from how it is drawn. */

export function sameValue(a: SettingValue, b: SettingValue): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

export const isChanged = (setting: Setting): boolean => !sameValue(setting.value, setting.default);

export const isNumber = (setting: Setting): boolean => setting.type === "int" || setting.type === "float";

/** Says what is wrong with a typed value, or nothing. */
export function problemWith(setting: Setting, text: string): string | undefined {
  if (!isNumber(setting)) return undefined;
  const value = Number(text.replace(",", "."));
  if (text.trim() === "" || Number.isNaN(value)) return "Type a number.";
  if (setting.type === "int" && !Number.isInteger(value)) return "Type a whole number.";
  const { min, max } = setting;
  const tooLow = typeof min === "number" && value < min;
  const tooHigh = typeof max === "number" && value > max;
  if (!tooLow && !tooHigh) return undefined;
  if (typeof min !== "number") return `At most ${max}.`;
  return typeof max === "number" ? `From ${min} to ${max}.` : `At least ${min}.`;
}

export const valueOf = (setting: Setting, text: string): SettingValue => (isNumber(setting) ? Number(text.replace(",", ".")) : text);

export function inWords(value: SettingValue): string {
  if (typeof value === "boolean") return value ? "On" : "Off";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "None";
  return value === "" ? "Empty" : String(value);
}

const KEPT_BACK = "Hidden"; // Mantella's name for the group it keeps off its own page

/** "Large Language Model: Narrations", or only the part when it already says it all. */
export function headOf({ group, part }: Setting): string {
  const name = group === KEPT_BACK ? "Rarely needed" : group;
  if (!part) return name;
  return part.startsWith(`${group}: `) ? part.slice(group.length + 2) : `${name}: ${part}`;
}
