import { useState } from "react";
import { useModels } from "../api/hooks";
import type { Model } from "../api/types";
import { useMode } from "../layout/mode";
import { Finder } from "./Finder";
import { FEW } from "./PagedRows";

/** Without the technical part: "deepseek/deepseek-chat | Context: 128k". */
const nameOnly = (model: Model): Model => ({ ...model, name: model.name.split(" |")[0]! });

/** Picks a model of a service. The services have hundreds, so it searches. */
export function ModelFinder({ service, current, onPick }: { service: string; current: string; onPick: (id: string) => void }) {
  const [text, setText] = useState("");
  const [page, setPage] = useState(1);
  const { advanced } = useMode();
  const models = useModels(service);
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  const found = (models.data?.items ?? []).filter(({ id, name }) => words.every((word) => `${id} ${name}`.toLowerCase().includes(word)));
  const onPage = found.slice((page - 1) * FEW, page * FEW);
  return (
    <>
      {!advanced && <p className="soft small">Any of these works. Haiku answers fastest and costs least, Sonnet writes richer answers, Opus writes the best but costs most and is slowest.</p>}
      <Finder
        what="model" text={text} onText={(next) => { setText(next); setPage(1); }} current={current}
        found={{ ...models, data: models.data && (advanced ? onPage : onPage.map(nameOnly)) }}
        page={page} size={FEW} total={found.length} onPage={setPage} onPick={(model) => onPick(model.id)}
      />
      {text.trim() && found.length === 0 && !models.loading && (
        <p><button type="button" className="btn" onClick={() => onPick(text.trim())}>Use "{text.trim()}" anyway</button></p>
      )}
    </>
  );
}
