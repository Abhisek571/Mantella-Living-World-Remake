import { useState, type ReactNode } from "react";
import { Link } from "react-router";
import { useSettings } from "../../api/hooks";
import { Page } from "../../layout/Page";
import { useManySettings, type Values } from "../../settings/useSettingSaver";
import { Box } from "../../shared/Box";
import { Pick } from "../../shared/inputs";
import { Loaded } from "../../shared/Loaded";
import { ModelFinder } from "../../shared/ModelFinder";
import { Row } from "../../shared/Row";
import { byId, choiceOf, exists, JOBS, MAIN, mainModel, valuesFor, valuesNow, type ById, type Job } from "./jobs";

export function ModelsPerJob() {
  const settings = useSettings();
  return (
    <Page name="Model per task" about="Mantella asks the AI model for more than NPC lines: a summary after each talk, who speaks next in a group, and more. Each of these tasks uses the main model, unless you give it a Claude model of its own.">
      <Box name="Tasks" about="Background tasks such as Conversation summary run after a talk, so a cheaper model there saves money without making NPCs slower. For Dialogue (group) and Action selection, the player waits for the answer: a faster model there makes talks quicker.">
        <Loaded of={settings} lines={8}>{({ items }) => <JobList all={byId(items)} />}</Loaded>
      </Box>
    </Page>
  );
}

function JobList({ all }: { all: ById }) {
  return (
    <>
      <Row name="Main model" tone="num">{mainModel(all).model}. Change it under <Link to="/ai">AI model (LLM)</Link></Row>
      {JOBS.filter((job) => exists(job, all)).map((job) => <JobRow key={job.name} job={job} all={all} />)}
    </>
  );
}

const SAME = "Same as main model";

function JobRow({ job, all }: { job: Job; all: ById }) {
  const [open, setOpen] = useState(false);
  const write = useManySettings();
  const main = mainModel(all);
  const choice = choiceOf(job, all);
  const model = String(all.get(job.model)?.value ?? "");
  const state = { main: SAME, follows: job.gate?.otherwise, special: job.special?.name, own: model }[choice];
  const special = job.special && choice !== "special" && all.has(job.special.id) ? job.special : null;

  const store = (next: Values) => void write(job.name, next, valuesNow(all, next));
  return (
    <>
      <Row
        name={job.name} changed={choice === "own"} tone={choice === "own" ? "num" : undefined}
        act={<>
          {choice !== "main" && <button type="button" className="btn" aria-label={`${SAME}: ${job.name}`} onClick={() => store(valuesFor(job, all, main.service, main.model))}>{SAME}</button>}
          <button type="button" className="btn" aria-expanded={open} aria-label={`${open ? "Close" : "Change"}: ${job.name}`} onClick={() => setOpen(!open)}>{open ? "Close" : "Change"}</button>
        </>}
      >
        {job.about}. Runs {job.when}. {state} <small className="soft">({job.model})</small>
      </Row>
      {open && (
        <OwnModel job={job} all={all} current={model} onPick={(next) => { store(next); setOpen(false); }}>
          {special && <button type="button" className="btn" onClick={() => { store({ [special.id]: true }); setOpen(false); }}>{special.name}</button>}
        </OwnModel>
      )}
    </>
  );
}

type OwnProps = { job: Job; all: ById; current: string; onPick: (next: Values) => void; children: ReactNode };

function OwnModel({ job, all, current, onPick, children }: OwnProps) {
  const [picked, setPicked] = useState(String(all.get(job.service)?.value || all.get(MAIN.service)?.value || ""));
  return (
    <div className="unfold">
      <div className="act left">
        <Pick name={`Service for ${job.name}`} value={picked} options={all.get(job.service)?.options ?? []} onChange={setPicked} />
        {children}
      </div>
      <ModelFinder key={picked} service={picked} current={current} onPick={(id) => onPick(valuesFor(job, all, picked, id))} />
    </div>
  );
}
