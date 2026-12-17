import { useState } from "react";
import { useSettings, useWorldState } from "../../api/hooks";
import type { Setting } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { useManySettings, useSettingSaver } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { Pick } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { ModelFinder } from "../../shared/ModelFinder";
import { Row } from "../../shared/Row";
import { TestRow } from "../../shared/TestRow";
import { byId, choiceOf, exists, JOBS, MAIN, mainModel, valuesForMain, valuesNow, type ById } from "../jobs/jobs";
import { KeyRow } from "./KeyRow";
import { modelNote } from "./services";

export function AiModel() {
  const settings = useSettings();
  return (
    <Page name="AI model (LLM)" about="The AI model, or LLM (large language model), writes everything NPCs say. Living World uses Claude, made by Anthropic. It runs on Anthropic's computers, so it needs a key of your own, and Anthropic charges your account a little for every answer.">
      <Loaded of={settings} lines={5}>{({ items }) => <Choices all={byId(items)} />}</Loaded>
      <AllSettings page="ai" />
    </Page>
  );
}

const LENGTH = "max_response_sentences_single";

function Choices({ all }: { all: ById }) {
  const { data: state } = useWorldState();
  const length = all.get(LENGTH);
  return (
    <>
      <Box name="API key" about="A key works like a password: it lets Living World use your Claude account. Make one on Anthropic's website, put some credit on that account, then paste the key here. You do this once.">
        {state && <KeyRow name="API key" service={state.ai.service} state={state.ai.key} />}
      </Box>
      <MainModel all={all} />
      {length && (
        <Box name="Answer length" about="The most sentences an NPC says in one answer. Shorter answers cost less, and NPCs finish talking sooner. 3 or 4 suits most talks; pick more if you like long stories.">
          <LengthRow setting={length} />
        </Box>
      )}
      <Box name="Test" about="Sends one short line to Claude and shows the answer and how long it took. Up to about 3 seconds feels like a normal talk. If it fails, the red text says what to do.">
        <TestRow what="ai" name="Answer" before="Not tried yet" />
      </Box>
      <SpeedAndCost all={all} />
    </>
  );
}

/** The service and the model belong together: a model of the old service does not exist in the new one. */
function MainModel({ all }: { all: ById }) {
  const now = mainModel(all);
  const [service, setService] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const write = useManySettings();
  const shown = service ?? now.service;
  // Living World offers only Claude: a second choice is there only for a player who still has another service set
  const services = all.get(MAIN.service)?.options ?? [];

  const pick = async (model: string) => {
    const next = valuesForMain(all, shown, model);
    if (!(await write("AI model", next, valuesNow(all, next)))) return;
    setOpen(false);
    setService(null);
  };
  const changeService = (next: string) => {
    setService(next === now.service ? null : next);
    setOpen(next !== now.service);
  };
  return (
    <Box name="Model" about="Which Claude model writes the answers. Every one of them plays NPCs well; they differ in speed and price. Haiku is the fastest and cheapest, Sonnet the usual pick, Opus writes best but is the slowest and dearest.">
      {services.length > 1 && (
        <Row name="AI service" act={<Pick name="AI service" value={shown} options={services} onChange={changeService} />}>
          {service ? "Now pick one of its models" : "Living World is made for Claude. Pick it here to use your Claude key"}
        </Row>
      )}
      <Row name="Model in use" tone="num" act={<>
        <button type="button" className="btn" aria-expanded={open} aria-label={open ? "Close" : "Change: Model"} onClick={() => { setOpen(!open); setService(null); }}>{open ? "Close" : "Change"}</button>
        <HelpButton id="ai" name="Model" />
      </>}>{service ? "" : <>{now.model} <small className="soft">{modelNote(now.model)}</small></>}</Row>
      {open && <ModelFinder key={shown} service={shown} current={now.model} onPick={(model) => void pick(model)} />}
    </Box>
  );
}

/** For "NPCs answer slowly" and "it costs too much": what else changes speed and price, and where it is. */
function SpeedAndCost({ all }: { all: ById }) {
  const others = JOBS.filter((job) => exists(job, all) && choiceOf(job, all) === "own").length;
  return (
    <Box name="Speed and cost" about="Answers too slow, or too dear? The model and the answer length above matter most. These pages of Advanced change it too. Living World already uses Anthropic's prompt cache, so the part of each request that repeats costs much less.">
      <Row name="Model per task" to="/jobs">
        Summaries and other work in the background can use a cheaper model.{others > 0 && (others === 1 ? " Now 1 task uses a model of its own." : ` Now ${others} tasks use models of their own.`)}
      </Row>
      <Row name="Prompt context" to="/told">How much NPCs are told with every answer. Less is faster and cheaper, more gives deeper answers</Row>
      <Row name="Vision" to="/vision">Screenshots sent along with your lines. Each one makes that answer slower and dearer</Row>
    </Box>
  );
}

const NO_LIMIT = "999"; // the most Mantella takes
const LENGTHS = ["2", "3", "4", "6", "8"];

function LengthRow({ setting }: { setting: Setting }) {
  const { shown, change } = useSettingSaver(setting);
  return (
    <Row name="Sentences per answer" act={<>
      <Pick name="Sentences per answer" value={String(shown)} options={[...LENGTHS, { value: NO_LIMIT, label: "No limit" }]} onChange={(value) => void change(Number(value))} />
      <HelpButton id="length" />
    </>}>At most</Row>
  );
}
