import { LineInput } from "../shared/inputs";

const edges = ["left", "right", "top", "bottom"];

export function parseOffset(text: string): Record<string, number> | undefined {
  try {
    const value = JSON.parse(text);
    return value && edges.every(edge => Number.isSafeInteger(value[edge])) ? value : undefined;
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    return undefined;
  }
}

export function CaptureOffset({ values, change }: { values: Record<string, number>; change: (text: string) => void }) {
  return <div className="filter-bar">{edges.map(edge =>
    <label key={edge}>{edge} (px) <LineInput numeric name={"Capture " + edge} value={String(values[edge])}
      check={text => text.trim() && Number.isSafeInteger(Number(text)) ? undefined : "Enter whole pixels."}
      onSave={text => change(JSON.stringify({ ...values, [edge]: Number(text) }))} /></label>
  )}</div>;
}
