import type { ReactNode } from "react";
import type { Setting } from "../api/types";
import { Pick } from "../shared/inputs";
import { Row } from "../shared/Row";
import { useSettingSaver } from "./useSettingSaver";

type Props = { setting: Setting; name: string; children?: ReactNode; more?: ReactNode };

/** A setting of Mantella with a list to pick from, under a plain name, for the pages in Basic. */
export function SettingPick({ setting, name, children, more }: Props) {
  const { shown, change } = useSettingSaver(setting);
  return <Row name={name} act={<><Pick name={name} value={String(shown)} options={setting.options ?? []} onChange={(value) => void change(value)} />{more}</>}>{children}</Row>;
}
