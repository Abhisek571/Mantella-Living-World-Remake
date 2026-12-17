import type { KeyboardEvent } from "react";
import type { Spot } from "./actions";
import { CENTRE, centreLines, HOLE, nameLines, slice, textPlace } from "./shape";

const LINE = 18;
const isPress = (event: KeyboardEvent): boolean => event.key === "Enter" || event.key === " ";

type Props = { head: string; sub: string; spots: Spot[]; pointed: Spot | null; onPoint: (spot: Spot | null) => void; onPress: (spot: Spot) => void; onBack?: () => void };

/** The drawn wheel. The middle says what the spot under the pointer does. */
export function Wheel({ head, sub, spots, pointed, onPoint, onPress, onBack }: Props) {
  const below = pointed ? centreLines(pointed.no ?? pointed.short) : [sub];
  const onKey = (event: KeyboardEvent, run: () => void) => {
    if (!isPress(event)) return;
    event.preventDefault();
    run();
  };
  return (
    <svg className="wheel" viewBox="0 0 500 500" role="group" aria-label="The wheel" onMouseLeave={() => onPoint(null)}>
      {spots.map((spot, at) => (
        <g
          key={spot.id} tabIndex={0} role="button" aria-label={spot.no ? `${spot.name}. ${spot.no}` : spot.name} aria-disabled={spot.no ? true : undefined}
          onMouseEnter={() => onPoint(spot)} onFocus={() => onPoint(spot)} onClick={() => onPress(spot)} onKeyDown={(event) => onKey(event, () => onPress(spot))}
        >
          <path className={classOf(spot)} d={slice(at)} />
          <SpotName spot={spot} at={at} />
        </g>
      ))}
      <g {...(onBack ? { tabIndex: 0, role: "button", "aria-label": "Back to the first ring", onClick: onBack, onKeyDown: (event: KeyboardEvent) => onKey(event, onBack) } : {})}>
        <circle cx={CENTRE} cy={CENTRE} r={HOLE} className={onBack ? "back" : "still"} />
        <text className="mid" x={CENTRE} y={CENTRE - 4}>{pointed?.name ?? head}</text>
        <text className="sub" x={CENTRE} y={CENTRE + 20}>{below.map((line, i) => <tspan key={line} x={CENTRE} dy={i ? LINE : 0}>{line}</tspan>)}</text>
      </g>
    </svg>
  );
}

function classOf({ no, opens, whose }: Spot): string {
  if (no) return "slot off";
  if (opens) return "slot more";
  return whose === "Living World" ? "slot new" : "slot";
}

function SpotName({ spot, at }: { spot: Spot; at: number }) {
  const [x, y] = textPlace(at);
  const lines = nameLines(spot.name);
  return (
    <text x={x} y={y + 5 - ((lines.length - 1) * LINE) / 2} className={spot.no ? "dim" : undefined}>
      {lines.map((line, i) => <tspan key={line} x={x} dy={i ? LINE : 0}>{line}</tspan>)}
    </text>
  );
}
