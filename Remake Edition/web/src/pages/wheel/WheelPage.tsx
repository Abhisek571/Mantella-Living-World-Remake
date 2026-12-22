import { useState } from "react";
import { HelpButton } from "../../layout/HelpPanel";
import { useMode } from "../../layout/mode";
import { Box } from "../../shared/Box";
import { EXAMPLES, spotsFor, type RingId, type Spot } from "./actions";
import { Wheel } from "./Wheel";

const GUARD = EXAMPLES[2]!;

/** Tries the wheel of the game, on Game and hotkeys. Nothing here reaches the game. */
export function WheelTry() {
  const [person, setPerson] = useState(GUARD);
  const { advanced } = useMode();
  const [inTalk, setInTalk] = useState(false);
  const [ring, setRing] = useState<RingId | null>(null);
  const [pointed, setPointed] = useState<Spot | null>(null);

  const turnTo = (next: RingId | null) => { setRing(next); setPointed(null); };
  const press = (spot: Spot) => (spot.opens ? turnTo(spot.opens) : setPointed(spot));
  return (
    <Box name="Action wheel" about={`In the game, look at an NPC and hold the wheel key. Try it here first: pick who you look at, then point at an option to read what it does. Nothing here reaches your game. A dim option does not fit right now.${advanced ? " Blue ones come from Living World." : ""}`}>
      <div className="pick" role="group" aria-label="Who you look at">
        {EXAMPLES.map((one) => <button key={one.name} type="button" aria-pressed={one === person} onClick={() => { setPerson(one); turnTo(null); }}>{one.name}</button>)}
      </div>
      <div className="pick" role="group" aria-label="In a talk or not">
        <button type="button" aria-pressed={inTalk} onClick={() => { setInTalk(true); turnTo(null); }}>In a talk</button>
        <button type="button" aria-pressed={!inTalk} onClick={() => { setInTalk(false); turnTo(null); }}>Not in a talk</button>
        <HelpButton id="wheel" />
      </div>
      <div className="try">
        <Wheel
          head={ring ?? person.name} sub={ring ? "Back" : inTalk ? "In a talk" : "Not in a talk"}
          spots={spotsFor(person, inTalk, ring)} pointed={pointed} onPoint={setPointed} onPress={press} onBack={ring ? () => turnTo(null) : undefined}
        />
        <div className="log" role="status">
          {pointed ? <About spot={pointed} /> : <span className="soft">Pick an option to see what it does.</span>}
      </div>
      </div>
    </Box>
  );
}

const fromWho = ({ opens, whose }: Spot): string => {
  if (opens) return "opens a second ring";
  return whose === "both" ? "from Mantella and Living World" : `from ${whose}`;
};

const About = ({ spot }: { spot: Spot }) => (
  <>
    <b>{spot.name}</b><span className="soft">, {fromWho(spot)}</span>
    <div>{spot.about}</div>
    {spot.no && <div className="bad">{spot.no}.</div>}
  </>
);
