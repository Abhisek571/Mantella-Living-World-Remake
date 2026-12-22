import { useState, type FormEvent, type ReactNode } from "react";
import { useDataProvider } from "@refinedev/core";
import type { KeyState } from "../../api/types";
import { useSave } from "../../save/SaveProvider";
import { Row } from "../../shared/Row";
import { SiteLink } from "../../shared/SiteLink";
import { keyPageOf, siteOf } from "./services";

type Props = { service: string; state: KeyState; name?: string; missing?: ReactNode; more?: ReactNode };

/** Takes a key and sends it to Mantella. missing: what to say instead when it also works without the key, so it is no problem. The page never gets a saved key back. */
export function KeyRow({ service, state, name = "Key", missing, more }: Props) {
  const [open, setOpen] = useState(false);
  if (state === "not needed") return <Row name={name} tone="ok">Not needed</Row>;
  const word = state === "saved" ? "Change" : "Add";
  return (
    <>
      <Row name={name} tone={state === "saved" ? "ok" : missing ? undefined : "bad"} act={<>
        <button type="button" className="btn" aria-expanded={open} aria-label={`${open ? "Close" : word}: ${name}`} onClick={() => setOpen(!open)}>{open ? "Close" : word}</button>
        {more}
      </>}>{state === "saved" ? "Saved" : (missing ?? <MissingKey service={service} />)}</Row>
      {open && <KeyForm service={service} onDone={() => setOpen(false)} />}
    </>
  );
}

function MissingKey({ service }: { service: string }) {
  const site = siteOf(service);
  if (!site) return "Missing. Make one at the service and paste it here";
  return <>Missing. Get a key at <SiteLink site={site} /> and paste it here</>;
}

export function KeyForm({ service, onDone, word = "Save" }: { service: string; onDone: () => void; word?: string }) {
  const provider = useDataProvider()();
  const save = useSave();
  const [key, setKey] = useState("");
  const keyPage = keyPageOf(service);
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const run = () => provider.custom!({ url: "key", method: "put", payload: { service, key: key.trim() } });
    if (!(await save({ what: `Key for ${service}`, run }))) return;
    setKey("");
    onDone();
  };
  return (
    <form className="unfold key" onSubmit={(event) => void submit(event)}>
      <input type="password" autoComplete="off" spellCheck={false} aria-label={`Key for ${service}`} placeholder={`Key for ${service}`} value={key} onChange={(event) => setKey(event.target.value)} />
      <button type="submit" className="btn main" disabled={!key.trim()}>{word}</button>
      <small className="soft">{keyPage && <>Make a key at <SiteLink site={keyPage} /> and copy it into this box. </>}It stays in Mantella's folder on this PC.</small>
    </form>
  );
}
