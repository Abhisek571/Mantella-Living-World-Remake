import { PresetPreview } from "../ai/PresetPreview";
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
    <Page name="Model per task" about="Choose which model handles each task. Custom assignments stay separate when you switch your main model.">
      <Box name="Tasks" about="Use a faster model for live dialogue or a lower cost model for summaries. Individual changes save immediately.">
        <Loaded of={settings} lines={8}>{({ items }) => <JobList all={byId(items)} />}</Loaded>
      </Box>
    </Page>
  );
}

function JobList({ all }: { all: ById }) {
  return (
    <>
      <TaskPresets all={all} />
      <Row name="Main model" tone="num">{mainModel(all).model}. Change it under <Link to="/ai">Language model (LLM)</Link></Row>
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
        name={job.name} changed={choice === "own"}
        act={<>
          {choice !== "main" && <button type="button" className="btn" aria-label={`${SAME}: ${job.name}`} onClick={() => store(valuesFor(job, all, main.service, main.model))}>{SAME}</button>}
          <button type="button" className="btn" aria-expanded={open} aria-label={`${open ? "Close" : "Change"}: ${job.name}`} onClick={() => setOpen(!open)}>{open ? "Close" : "Change"}</button>
        </>}
      >
        <span className={choice === "own" ? "used" : "num"}>{state}</span><br />{job.about}. Runs {job.when}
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
      <p className="soft small">Setting <code>{job.model}</code> · Selecting a model saves it immediately.</p>
      <div className="act left">
        <Pick name={`Service for ${job.name}`} value={picked} options={all.get(job.service)?.options ?? []} onChange={setPicked} />
        {children}
      </div>
      <ModelFinder key={picked} service={picked} current={current} onPick={(id) => onPick(valuesFor(job, all, picked, id))} />
    </div>
  );
}

/** Keep providers and disabled or inherited tasks unchanged, including fallback and vision. */
function TaskPresets({ all }: { all: ById }) {
  const write = useManySettings();
  const main = mainModel(all);
  if (!main.model || !main.service) return null;
  const plans = [
    { label: "Use main model", include: () => true },
    { label: "Main model for live dialogue", include: (job: Job) => ["multi_npc_model", "game_master_model", "advanced_actions_model"].includes(job.model) },
    { label: "Main model for memories", include: (job: Job) => ["summary_model", "thoughts_model", "reflection_model"].includes(job.model) },
  ].map(({ label, include }) => {
    const next: Values = {};
    const changes: string[] = [];
    for (const job of JOBS) {
      if (!include(job) || !exists(job, all) || choiceOf(job, all) !== "own") continue;
      if (all.get(job.service)?.value !== main.service || ["fallback_model", "vision_model"].includes(job.model)) continue;
      changes.push(`${job.name} · ${all.get(job.model)?.value} → ${main.model}`);
      Object.assign(next, valuesFor(job, all, main.service, main.model));
    }
    return { label, changes, next };
  });
  return <PresetPreview name="Task preset" plans={plans}
    note="Only custom tasks on your current service change. Vision and fallback stay as set. A different model can increase costs."
    apply={next => write("Task preset", next, valuesNow(all, next))} />;
}
