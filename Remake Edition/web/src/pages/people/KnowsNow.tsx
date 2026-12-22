import { useDataProvider } from "@refinedev/core";
import { useAsk } from "../../api/hooks";
import type { Fact, Facts, PromptPart } from "../../api/types";
import { useMode } from "../../layout/mode";
import { useSaved } from "../../save/useSaved";
import { Box } from "../../shared/Box";
import { Tick } from "../../shared/inputs";
import { Empty, Loaded } from "../../shared/Loaded";
import { Meter } from "../../shared/Meter";
import { MANY, PagedRows } from "../../shared/PagedRows";
import { AddText } from "./AddText";
import { HeardNews } from "./HeardNews";
import type { ViewProps } from "./PersonView";

export function KnowsNow({ person, path }: ViewProps) {
  const { advanced } = useMode();
  const facts = useAsk<Facts>(`${path}/facts`);
  return (
    <>
      <Box name="Facts from your game" about={<>What is true in your save right now. {person.name} knows these things when you talk.{facts.data?.items.some(canChange) && ` Untick one to make ${person.name} forget it.`}</>}>
      <div className={advanced ? "facts" : undefined}>
        <div className="factlist">
          <Loaded of={facts}>
            {({ items }) => <>
              {items.length === 0 && <Empty>Nothing yet. This fills in by itself when you travel together, owe each other gold, marry or cause trouble.</Empty>}
              <PagedRows items={items} size={MANY}>{(fact) => <FactLine key={fact.id} fact={fact} path={path} />}</PagedRows>
            </>}
          </Loaded>
          <AddText resource={`${path}/facts`} what="Fact" button="Tell them something new" name={`What ${person.name} should know`} hint="Dova is looking for a house in Riverwood." />
        </div>
        {advanced && <Sent path={path} />}
      </div>
      <Meter what="Room for facts" used={facts.data?.used} room={facts.data?.room} full={`There is nearly more to tell ${person.name} than fits. Promises, debts and who you are to them go first.`} />
      </Box>
      <HeardNews person={person} path={path} />
    </>
  );
}

/** What the game says itself cannot be unticked. */
const canChange = (fact: Fact): boolean => fact.can_change !== false;

function FactLine({ fact, path }: { fact: Fact; path: string }) {
  const provider = useDataProvider()();
  const { shown, change } = useSaved(fact.known, shorten(fact.text), (known) =>
    provider.update({ resource: `${path}/facts`, id: fact.id, variables: { known } }));
  if (!canChange(fact)) return <p className="fixed"><span>{fact.text}</span><small>{fact.source}. Cannot be unticked</small></p>;
  return (
    <label>
      <Tick name={fact.text} on={shown} onChange={(on) => void change(on)} />
      <span>{fact.text}</span>
      <small>{fact.source}</small>
    </label>
  );
}

const SHORT = 40;
export const shorten = (text: string): string => (text.length > SHORT ? `${text.slice(0, SHORT).trimEnd()}...` : text);

/** The text the model gets about this person, as it is sent. */
function Sent({ path }: { path: string }) {
  const prompt = useAsk<PromptPart[]>(`${path}/prompt`);
  return (
    <div className="sent">
      <b>What the model (LLM) reads about them</b>
      <Loaded of={prompt}>
        {(items) => <>
          {items.length === 0 && <Empty>Nothing yet.</Empty>}
          {items.map(({ title, text }) => <div key={title}><small>{title}</small><p>{text}</p></div>)}
        </>}
      </Loaded>
    </div>
  );
}
