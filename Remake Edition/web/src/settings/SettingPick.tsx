import type { ReactNode } from "react";
import type { Setting } from "../api/types";
import { Pick } from "../shared/inputs";
import { Row } from "../shared/Row";
import { useSettingSaver } from "./useSettingSaver";

/** labelOf: the words shown for a choice, when they differ from the value Mantella saves. */
type Props = { setting: Setting; name: string; children?: ReactNode; more?: ReactNode; labelOf?: (value: string) => string };

/** A setting of Mantella with a list to pick from, under a plain name, for the pages in Basic. */
export function SettingPick({ setting, name, children, more, labelOf }: Props) {
  const { shown, change } = useSettingSaver(setting);
  const options = (setting.options ?? []).map((value) => ({ value: String(value), label: labelOf ? labelOf(String(value)) : String(value) }));
  return <Row name={name} act={<><Pick name={name} value={String(shown)} options={options} onChange={(value) => void change(value)} />{more}</>}>{children}</Row>;
}
