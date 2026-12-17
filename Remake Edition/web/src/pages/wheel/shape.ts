/** The geometry and the text of the drawn wheel. */
export const CENTRE = 250;
export const HOLE = 106;
const INNER = 112;
const OUTER = 242;
const TEXT_AT = 178;
const SPOT_DEGREES = 45;
const FIRST_SPOT = -67.5; // the first spot is right of the top: the game has four on each side
const LETTERS_IN_CENTRE = 24;
const LETTERS_ON_SPOT = 9;

function point(radius: number, degrees: number): [number, number] {
  const angle = (degrees * Math.PI) / 180;
  return [round(CENTRE + radius * Math.cos(angle)), round(CENTRE + radius * Math.sin(angle))];
}
const round = (value: number): number => Math.round(value * 10) / 10;
const degreesOf = (spot: number): number => FIRST_SPOT + spot * SPOT_DEGREES;

export function slice(spot: number): string {
  const [from, to] = [degreesOf(spot) - SPOT_DEGREES / 2, degreesOf(spot) + SPOT_DEGREES / 2];
  return `M${point(INNER, from)}L${point(OUTER, from)}A${OUTER} ${OUTER} 0 0 1 ${point(OUTER, to)}L${point(INNER, to)}A${INNER} ${INNER} 0 0 0 ${point(INNER, from)}Z`;
}

export const textPlace = (spot: number): [number, number] => point(TEXT_AT, degreesOf(spot));

/** Splits a text for the centre in two lines at a space. */
export function centreLines(text: string): string[] {
  if (text.length <= LETTERS_IN_CENTRE) return [text];
  const cut = text.lastIndexOf(" ", LETTERS_IN_CENTRE);
  return cut < 0 ? [text] : [text.slice(0, cut), text.slice(cut + 1)];
}

/** A long name of two words stands on two lines. */
export function nameLines(name: string): string[] {
  const cut = name.lastIndexOf(" ");
  return cut > 0 && name.length > LETTERS_ON_SPOT ? [name.slice(0, cut), name.slice(cut + 1)] : [name];
}
