import type { ReactNode } from "react";
import type { Setting } from "../api/types";
import { TickRow } from "../shared/TickRow";
import { useSettingSaver } from "./useSettingSaver";

type Props = { setting: Setting; name: string; children?: ReactNode; more?: ReactNode };

/** An on-off setting of Mantella under a plain name, for the pages in Basic. */
export function SettingTick({ setting, name, children, more }: Props) {
  const { shown, change } = useSettingSaver(setting);
  return <TickRow name={name} on={shown === true} onChange={(on) => void change(on)} more={more}>{children}</TickRow>;
}
