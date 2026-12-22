import { PresetPreview } from "./PresetPreview";
import { useState } from "react";
import { useSettings, useWorldState } from "../../api/hooks";
import type { Setting } from "../../api/types";
import { HelpButton } from "../../layout/HelpPanel";
import { Page } from "../../layout/Page";
import { AllSettings } from "../../settings/AllSettings";
import { useManySettings, useSettingSaver, type Values } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { Pick } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { ModelFinder } from "../../shared/ModelFinder";
import { Row } from "../../shared/Row";
import { TestRow, useTest } from "../../shared/TestRow";
import { byId, choiceOf, exists, JOBS, MAIN, mainModel, valuesForMain, valuesNow, type ById } from "../jobs/jobs";
import { KeyRow } from "./KeyRow";
import { modelNote } from "./services";

export function AiModel() {
  const settings = useSettings();
  return (
    <Page name="Language model (LLM)" about="Choose how NPCs answer. Your provider may charge for every reply and test.">
      <Loaded of={settings} lines={5}>{({ items }) => <Choices all={byId(items)} />}</Loaded>
      <AllSettings page="ai" />
    </Page>
  );
}

const LENGTH = "max_response_sentences_single";

function Choices({ all }: { all: ById }) {
  const { data: state } = useWorldState();
  const length = all.get(LENGTH);
  const test = useTest("ai", true);
  return (
    <div className="cols">
      <div>
        <Box name="API key" about="A key works like a password: it lets Living World use your Claude account. Make one on Anthropic's website, put some credit on that account, then paste the key here. You do this once.">
          {state && <KeyRow name="API key" service={state.ai.service} state={state.ai.key} />}
        </Box>
        <MainModel all={all} />
        {length && (
          <Box name="Answer length" about="Preview limits for conversations or adjust the single NPC limit directly. Direct edits save immediately.">
            <ReplyPresets all={all} />
            <LengthRow setting={length} />
          </Box>
        )}
      </div>
      <div>
        <Box name="Test" about="Test sends one short request to the selected model. Your provider may charge for it.">
          <TestRow test={test} name="Answer" before="Not tried yet" />
        </Box>
        <SpeedAndCost all={all} />
      </div>
    </div>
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
    if (!(await write("Language model", next, valuesNow(all, next)))) return;
    setOpen(false);
    setService(null);
  };
  const changeService = (next: string) => {
    setService(next === now.service ? null : next);
    setOpen(next !== now.service);
  };
  return (
    <Box name="Model" about="Choosing a model saves it immediately. Tasks that use the main model follow your selection.">
      {services.length > 1 && (
        <Row name="Model service" act={<Pick name="Model service" value={shown} options={services} onChange={changeService} />}>
          {service ? "Now pick one of its models" : "Living World is made for Claude. Pick it here to use your Claude key"}
        </Row>
      )}
      <Row name="Model in use" tone="num" act={<>
        <button type="button" className="btn" aria-expanded={open} aria-label={open ? "Close" : "Change: Model"} onClick={() => { setOpen(!open); setService(null); }}>{open ? "Close" : "Change"}</button>
        <HelpButton id="ai" name="Model" />
      </>}>{service ? "" : <>{now.model}<br /><small className="soft">{modelNote(now.model)}</small></>}</Row>
      {open && <ModelFinder key={shown} service={shown} current={now.model} onPick={(model) => void pick(model)} />}
    </Box>
  );
}

/** For "NPCs answer slowly" and "it costs too much": what else changes speed and price, and where it is. */
function SpeedAndCost({ all }: { all: ById }) {
  const others = JOBS.filter((job) => exists(job, all) && choiceOf(job, all) === "own").length;
  return (
    <Box name="Speed and cost" about="Review background tasks, memory and screenshots before increasing usage.">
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
    </>} />
  );
}

const GROUP_LENGTH = "max_response_sentences_multi";
const REPLIES = [
  { label: "Brief", single: 2, group: 4 },
  { label: "Balanced", single: 4, group: 12 },
  { label: "Detailed", single: 8, group: 16 },
];

function ReplyPresets({ all }: { all: ById }) {
  const write = useManySettings();
  const plans = REPLIES.map(({ label, single, group }) => {
    const next: Values = {};
    const changes: string[] = [];
    for (const [id, value, name] of [[LENGTH, single, "One NPC"], [GROUP_LENGTH, group, "Group"]] as const) {
      const current = all.get(id);
      if (!current || current.value === value) continue;
      next[id] = value;
      changes.push(`${name} · ${current.value} → ${value} sentences maximum`);
    }
    return { label, next, changes };
  });
  return <PresetPreview name="Reply preset" plans={plans}
    note="Longer replies can take more time and cost more. Your model stays the same."
    apply={next => write("Reply preset", next, valuesNow(all, next))} />;
}
