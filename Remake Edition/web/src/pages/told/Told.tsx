import { PresetPreview } from "../ai/PresetPreview";
import { useDataProvider } from "@refinedev/core";
import { useAsk, useSettings, useWorldState } from "../../api/hooks";
import type { Limits } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Page } from "../../layout/Page";
import { useSaved } from "../../save/useSaved";
import { AllSettings } from "../../settings/AllSettings";
import { SettingTick } from "../../settings/SettingTick";
import { Box } from "../../shared/Box";
import { LineInput } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { Row } from "../../shared/Row";
import { TrySearch } from "./TrySearch";

export function Told() {
  const limits = useAsk<Limits>("limits");
  const settings = useSettings();
  const { data: state } = useWorldState();
  const find = (id: string) => settings.data?.items.find((one) => one.id === id);
  const [thoughts, reflections] = [find("inner_monologue_enabled"), find("personal_reflection_enabled")];
  return (
    <Page name="Prompt context" about="Choose how much game history and character knowledge reaches the model with each reply.">
      <div className="cols">
        <div>
          <Box name="Source priority" about="When two sources disagree, the higher one wins. This keeps NPCs from remembering things that are no longer true in your save.">
            <Row name="1. What the game says" act={<HelpButton id="facts" name="What the game says" />}>True in your save right now: debts, marriage, who travels with you</Row>
            <Row name="2. World knowledge">Lore and places. Each person knows only some</Row>
            <Row name="3. What they remember" act={<HelpButton id="search" name="What they remember" />}>Written down by each person after you talked</Row>
          </Box>

          {(thoughts || reflections) && (
            <Box name="Inner monologue and reflections" about="Extra notes the language model writes for NPCs, so they grow over time. Each one is an extra request after a talk: it costs a little, but never makes an answer slower.">
              {thoughts && <SettingTick setting={thoughts} name="Inner monologue" more={<HelpButton id="thoughts" />}>After each talk, the NPC writes down what they really think of you</SettingTick>}
              {reflections && <SettingTick setting={reflections} name="Reflections" more={<HelpButton id="reflections" />}>Now and then, the NPC looks back over many talks at once</SettingTick>}
            </Box>
          )}

        </div>
        <div>
          <Box name="Token budget" about="A group shares the budget. The hard cap limits the combined context for each NPC.">
            <Loaded of={limits} lines={4}>{(data) => <ContextBudget limits={data} />}</Loaded>
          </Box>

          {state?.can?.includes("memory_search") && <TrySearch />}
        </div>
      </div>
      <AllSettings page="told" />
    </Page>
  );
}

const LIMIT_ROWS: { id: keyof Limits; name: string; about: string }[] = [
  { id: "close", name: "Followers, friends, family", about: "Tokens per NPC who is close to you" },
  { id: "others", name: "Other NPCs", about: "Tokens per NPC. Lower keeps talks with strangers cheap" },
  { id: "facts", name: "Game facts", about: "Tokens for what is true in your save, on top of that" },
  { id: "most", name: "Hard cap per NPC", about: "The most for one NPC, everything added up" },
];
const MOST_TOKENS = 20_000;

function tokenProblem(text: string): string | undefined {
  const value = Number(text);
  const fine = text.trim() !== "" && Number.isInteger(value) && value >= 0 && value <= MOST_TOKENS;
  return fine ? undefined : `A whole number from 0 to ${MOST_TOKENS}.`;
}

function LimitRow({ id, name, about, limits }: { id: keyof Limits; name: string; about: string; limits: Limits }) {
  const provider = useDataProvider()();
  const { shown, change } = useSaved(limits[id], name, (value) => provider.custom!({ url: "limits", method: "put", payload: { ...limits, [id]: value } }));
  return (
    <Row name={name} act={<>
      <LineInput name={name} numeric value={String(shown)} check={tokenProblem} onSave={(text) => void change(Number(text))} />
      {id === "close" && <HelpButton id="room" name={name} />}
    </>}>
      {about}
      {id !== "most" && limits.most > 0 && <div>
        <meter aria-label={name + " share of cap"} min={0} max={limits.most} value={Math.min(limits.most, shown)} />
        {shown > limits.most && <small> Above cap</small>}
      </div>}
    </Row>
  );
}

const BUDGETS = [
  { label: "Compact", next: { close: 750, others: 200, facts: 150, most: 1000 } },
  { label: "Balanced", next: { close: 1500, others: 400, facts: 200, most: 2000 } },
  { label: "Detailed", next: { close: 3000, others: 800, facts: 400, most: 4000 } },
];

function ContextBudget({ limits }: { limits: Limits }) {
  const provider = useDataProvider()();
  const { change } = useSaved(limits, "Context preset", payload => provider.custom!({ url: "limits", method: "put", payload }));
  const plans = BUDGETS.map(({ label, next }) => ({
    label, next,
    changes: LIMIT_ROWS.filter(({ id }) => limits[id] !== next[id]).map(({ id, name }) => `${name} · ${limits[id]} → ${next[id]} tokens`),
  }));
  return (
    <>
      <PresetPreview name="Context preset" plans={plans} note="More context can increase cost and response time." apply={change} />
      <p className="soft small">Current allowances relative to the cap. Individual edits save on Enter or when you leave a field.</p>
      {LIMIT_ROWS.map(row => <LimitRow key={row.id} {...row} limits={limits} />)}
    </>
  );
}
