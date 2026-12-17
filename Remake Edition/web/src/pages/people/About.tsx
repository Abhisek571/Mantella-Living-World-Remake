import { useAsk } from "../../api/hooks";
import type { Own, Person } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { useMode } from "../../layout/mode";
import { Box } from "../../shared/Box";
import { capital } from "../../shared/Lines";
import { Row } from "../../shared/Row";
import type { TabProps } from "./PersonView";
import { RightNow } from "./RightNow";

type Known = { name: string; of: (person: Person) => string | null };
const WITH_YOU: Known[] = [
  { name: "How they see you", of: (person) => person.stand },
  { name: "Their mood now", of: (person) => person.feels },
];
const ABILITIES: Known[] = [
  { name: "Knows about", of: (person) => person.knows?.replace(/^knows /i, "") ?? null },
  { name: "Good at", of: (person) => person.good_at },
  { name: "Bad at", of: (person) => person.bad_at },
];

const linesOf = (rows: Known[], person: Person) =>
  rows.flatMap(({ name, of }) => { const text = of(person); return text ? [<Row key={name} name={name}>{capital(text)}</Row>] : []; });

export function About({ person, path, openTab }: TabProps) {
  const { advanced } = useMode();
  const own = useAsk<Own>(`${path}/own`);
  const bio = own.data?.bio || own.data?.original?.bio;
  const withYou = linesOf(WITH_YOU, person);
  const abilities = linesOf(ABILITIES, person);
  return (
    <>
      <Box
        name="Bio" about={`Who ${person.name} is in every playthrough. The AI reads this before ${person.name} answers you.`}
        act={<button type="button" className="btn" aria-label="Change the bio in the override" onClick={() => openTab("yours")}>Open the override</button>}
      >
        <p className="bio">{bio ?? (own.loading ? "" : `No bio yet. Press Open the override to write one for ${person.name}.`)}</p>
      </Box>
      <Box name="Your relationship">
        {withYou.length > 0 ? withYou : <p className="soft">Nothing yet. Talk with {person.name} a few times in the game, and you can see here what they think of you.</p>}
      </Box>
      {own.data && <RightNow name={person.name} path={path} own={own.data} />}
      {abilities.length > 0 && <Box name="Knowledge and skills" about={`What ${person.name} can talk about, and what they are no help with.`}>{abilities}</Box>}
      {advanced && person.thought && (
        <Box name="Private thought" about={`What ${person.name} thought after your last talk, but did not tell you.`} act={<HelpButton id="thoughts" name="Private thought" />}>
          <p className="bio">{person.thought}</p>
        </Box>
      )}
    </>
  );
}
