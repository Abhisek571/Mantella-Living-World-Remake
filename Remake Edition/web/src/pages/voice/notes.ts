import { noteFor } from "../ai/services";

/** What each voice service is like, by the start of the name Mantella gives it. A service not named here gets no note. */
const SERVICES: [RegExp, string][] = [
  [/^pocket/i, "Pocket TTS runs on this PC and is Mantella's usual pick. With the free sign-in below, NPCs sound like they do in the game. A good first pick."],
  [/^xtts/i, "XTTS sounds the most natural. Install XTTS for Mantella first. It can use only an NVIDIA graphics card; without one it runs on the processor, which is slower: then run it on another PC, or pick Pocket TTS."],
  [/^piper/i, "Piper is the fastest and lightest, good for a weaker PC. It sounds flatter, and NPCs of one voice type share one voice."],
];
export const voiceServiceNote = (service: string): string => noteFor(SERVICES, service);

/** What to try after a failed voice test. xttsHere: XTTS is set to run on this PC. */
export function voiceTestHelp(service: string, xttsHere: boolean): string {
  if (!/^xtts/i.test(service)) return "To keep playing meanwhile, pick another voice service above.";
  return xttsHere
    ? "Fill in the XTTS folder above so it can be started, or start xtts-api-server-mantella.exe in that folder yourself. Then test again."
    : "Check that XTTS runs on that PC, and that the address above is the one it shows. Then test again.";
}
