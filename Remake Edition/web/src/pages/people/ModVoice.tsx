import { useEffect, useState } from "react";
import { addressOf, call, TEST_WITHIN_MS, type ApiError } from "../../api/client";
import { useAsk, type Loading } from "../../api/hooks";
import type { ModClip, ModVoice, ModVoices } from "../../api/types";
import { Field } from "../../shared/inputs";
import { TickRow } from "../../shared/TickRow";

const WATCH_EVERY_MS = 1_000;
const PERMISSION = "Only use a voice if the voice actor and the mod author allow it. Permission for normal talk does not cover sex scenes.";
const XTTS_HAS_IT = "already has a voice";
/** As XTTS matches a voice name, and as the server names the folder: lowercase, no spaces. */
const xttsName = (name: string): string => name.toLowerCase().replace(/ /g, "");

export type ModVoicesFound = { found: Loading<ModVoices>; search: () => Promise<void>; trouble: string };

/** The voices found in the player's mods. While a search runs, it is asked again every second. */
export function useModVoices(): ModVoicesFound {
  const [watching, setWatching] = useState(false);
  const [trouble, setTrouble] = useState("");
  const found = useAsk<ModVoices>("mod-voices", { every: watching ? WATCH_EVERY_MS : undefined });
  const running = found.data?.running ?? false;
  useEffect(() => { if (!running && watching && found.data) setWatching(false); }, [running, watching, found.data]);
  const search = async () => {
    setTrouble("");
    try {
      await call<ModVoices>("POST", "mod-voices/search");
      setWatching(true);
      found.again();
    } catch (error) {
      setTrouble((error as ApiError).message);
    }
  };
  return { found, search, trouble };
}

/** The search button, how far it is, and what it found. */
export function SearchMods({ found, search, trouble }: ModVoicesFound) {
  const data = found.data;
  const own = data?.items.filter((voice) => voice.own).length ?? 0;
  const npcs = data?.items.reduce((sum, voice) => sum + voice.npcs.length, 0) ?? 0;
  return (
    <div className="mod-search">
      <div className="act left">
        <button type="button" className="btn main" disabled={data?.running} onClick={() => void search()}>
          {data?.searched ? "Search my mods again" : "Search my mods"}
        </button>
        {data?.running && <span role="status">Looking through your mods: {data.progress ?? "starting"}</span>}
      </div>
      {!data?.searched && !data?.running && <p className="soft small">Looks through the mods you have turned on for NPCs with their own recorded voice. It takes under a minute, changes nothing and sends nothing anywhere.</p>}
      {data?.searched && !data.running && <p className="soft small">Found {npcs} {npcs === 1 ? "NPC" : "NPCs"} with recorded lines, and {own} {own === 1 ? "voice" : "voices"} that only one to three NPCs use, such as a follower's own{data.unread > 0 && `. ${data.unread} files could not be read`}. Voices of children are never listed.</p>}
      {(trouble || data?.error) && <p className="bad" role="alert">{trouble || `The search stopped: ${data?.error}`}</p>}
    </div>
  );
}

/** The voice of one NPC in the player's mods, or nothing. */
export function voiceOf(voices: ModVoice[], name: string): ModVoice | undefined {
  const wanted = name.trim().toLowerCase();
  return voices.find((voice) => voice.npcs.some((npc) => npc.name.toLowerCase() === wanted));
}

/** Whether an NPC's voice is this one: its voice type, or the name XTTS has it under. */
export const isVoice = (value: string, voice: ModVoice): boolean =>
  [voice.id, voice.pick_as].some((name) => name && value.toLowerCase() === name.toLowerCase());

type ClipProps = { voice: ModVoice; found: ModVoicesFound; name: string; used: boolean; onUse: (voice: string) => void };

/** Makes a clip of their recorded lines to listen to, then lets the player use it. */
export function ModClipPlayer({ voice, found, name, used, onUse }: ClipProps) {
  const useAs = voice.installed && voice.pick_as ? voice.pick_as : voice.id; // once XTTS has it, under the name it has there
  const [clip, setClip] = useState<ModClip | null>(null);
  const [trouble, setTrouble] = useState("");
  useEffect(() => {
    let current = true;
    setClip(null);
    setTrouble("");
    call<ModClip>("POST", "mod-voices/clip", { body: { voice: voice.id }, within: TEST_WITHIN_MS })
      .then((made) => { if (current) setClip(made); }, (error: ApiError) => { if (current) setTrouble(error.message); });
    return () => { current = false; };
  }, [voice.id]);

  return (
    <div className="mod-clip">
      <p><b>{name}</b> has a recorded voice in {voice.mod}: {voice.lines} lines.</p>
      {!clip && !trouble && <p className="soft" role="status">Making a short clip of their best lines. This takes a few seconds.</p>}
      {trouble && <p className="bad" role="alert">{trouble}</p>}
      {clip && !clip.ready && <p className="soft">{clip.text} Pick a ready-made voice instead.</p>}
      {clip?.ready && <>
        <audio controls preload="none" src={addressOf("mod-voices/clip.wav", { voice: voice.id, made: clip.seconds })} aria-label={`The voice of ${name} from their mod`} />
        <p className="soft small">{clip.text} This is how they sound in their mod.</p>
      </>}
      <WhatHappens voice={voice} found={found} name={name} ready={!!clip?.ready} />
      {clip?.ready && (used
        ? <p className="ok">{name} gets this voice when you save.</p>
        : <div className="act left"><button type="button" className="btn main" onClick={() => onUse(useAs)}>Use this voice for {name}</button></div>)}
    </div>
  );
}

/** What the chosen voice service does with a voice from a mod, in one line, and for XTTS the install. */
function WhatHappens({ voice, found, name, ready }: { voice: ModVoice; found: ModVoicesFound; name: string; ready: boolean }) {
  const data = found.found.data;
  if (!data) return null;
  if (data.use === "copies") return <p className="soft">Your voice service, {data.service}, copies this voice from the game by itself the first time {name} talks. There is nothing to install.</p>;
  if (data.use === "none") return <p className="soft">Your voice service, {data.service}, cannot copy voices. Pick a ready-made voice below that sounds close, or switch to XTTS on the AI and voice page.</p>;
  return ready ? <XttsInstall voice={voice} found={found} /> : null;
}

function XttsInstall({ voice, found }: { voice: ModVoice; found: ModVoicesFound }) {
  const [allowed, setAllowed] = useState(false);
  const [replace, setReplace] = useState(false);
  const [ownName, setOwnName] = useState("");
  const [said, setSaid] = useState({ text: "", ok: true });
  const pickAs = voice.pick_as ?? xttsName(voice.id);
  const send = async (method: "POST" | "DELETE") => {
    const body = { voice: voice.id, allowed, replace, ...(ownName.trim() && { name: ownName.trim() }) };
    try {
      const done = await call<{ text: string }>(method, "mod-voices/install", method === "POST" ? { body } : { query: { voice: pickAs } });
      setSaid({ text: done.text, ok: true });
      found.found.again();
    } catch (error) {
      setSaid({ text: (error as ApiError).message, ok: false });
    }
  };
  if (voice.installed) {
    return (
      <>
        <div className="act left">
          <span className="ok">XTTS has this voice.</span>
          <button type="button" className="btn" onClick={() => void send("DELETE")}>Take it out of XTTS</button>
          {said.text && <span className={said.ok ? "soft" : "bad"}>{said.text}</span>}
        </div>
        {voice.file && <p className="soft small">The file is <code>{voice.file}</code></p>}
        <WhatToPick voice={voice} />
      </>
    );
  }
  return (
    <>
      <p className="soft">XTTS can only speak with this voice once you give it the clip.</p>
      <TickRow name="I may use this voice" on={allowed} onChange={setAllowed}>{PERMISSION}</TickRow>
      {(voice.taken || (!said.ok && said.text.includes(XTTS_HAS_IT))) && (
        <TickRow name="Replace it" on={replace} onChange={setReplace}>
          XTTS already has a voice of its own named {ownName.trim() ? xttsName(ownName.trim()) : pickAs}. Tick this to use the clip from your mod instead. The old one is kept aside and comes back when you take this one out.
        </TickRow>
      )}
      <Field
        name="Name this voice (you can leave it empty)" hint="Raspy elf" value={ownName} onChange={setOwnName}
        note={`A name of your own makes it easy to find and to pick for any NPC later. Left empty, XTTS calls it ${pickAs}. Letters, numbers, spaces, - and _ only.`}
      />
      <div className="act left">
        <button type="button" className="btn" disabled={!allowed} onClick={() => void send("POST")}>Give this voice to XTTS</button>
        {said.text && <span className={said.ok ? "ok" : "bad"} role="status">{said.text}</span>}
      </div>
    </>
  );
}

/** The name of an installed voice in XTTS, and where that name comes from. */
function WhatToPick({ voice }: { voice: ModVoice }) {
  const pickAs = voice.pick_as ?? xttsName(voice.id);
  const why = pickAs === xttsName(voice.id)
    ? `${voice.id} is the voice type name from the mod; XTTS knows it in small letters without spaces.`
    : `That is the name you gave it, in small letters without spaces, as XTTS knows it. In the mod it is the voice type ${voice.id}.`;
  return (
    <p className="soft small">
      To give this voice to any NPC, pick <b>{pickAs}</b> under Ready-made voice. {why}
    </p>
  );
}

/** The Edit tab's part: this NPC's own voice from their mod, once the mods were searched. */
export function TheirModVoice({ name, value, onUse }: { name: string; value: string; onUse: (voice: string) => void }) {
  const found = useModVoices();
  const data = found.found.data;
  const voice = data?.searched && !data.running ? voiceOf(data.items, name) : undefined;
  return (
    <div className="their-voice">
      <h4>Their voice from their mod</h4>
      {voice
        ? <ModClipPlayer voice={voice} found={found} name={name} used={isVoice(value, voice)} onUse={onUse} />
        : <>
          {data?.searched && !data.running && <p className="soft">No recorded voice of {name} was found in your mods. Pick a ready-made voice below.</p>}
          {!data?.searched && <p className="soft">If {name} comes from a mod with recorded lines, you can use that voice here.</p>}
          <SearchMods {...found} />
        </>}
    </div>
  );
}
