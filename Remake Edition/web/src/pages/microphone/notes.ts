import { noteFor } from "../ai/services";

/** What each speech recognition service is like, by the start of the name Mantella gives it. Others get no note. */
const SERVICES: [RegExp, string][] = [
  [/^moonshine/i, "Moonshine is fast and runs on this PC. It understands English only."],
  [/^whisper/i, "Whisper understands many languages and accents. It is usually slower than Moonshine."],
];
export const speechServiceNote = (service: string): string => noteFor(SERVICES, service);
