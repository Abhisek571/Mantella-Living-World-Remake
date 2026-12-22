import { useState } from "react";
import { useDataProvider } from "@refinedev/core";
import { useSave } from "../../save/SaveProvider";
import { TextForm } from "./TextForm";

type Props = { resource: string; what: string; button: string; name: string; hint: string; onAdded?: () => void };

/** A button that opens a text to add to a list of this person: a memory or a fact. */
export function AddText({ resource, what, button, name, hint, onAdded }: Props) {
  const provider = useDataProvider()();
  const save = useSave();
  const [open, setOpen] = useState(false);
  const add = async (text: string) => {
    if (!(await save({ what, run: () => provider.create({ resource, variables: { text } }) }))) return;
    setOpen(false);
    onAdded?.();
  };
  if (!open) return <div className="act left"><button type="button" className="btn" onClick={() => setOpen(true)}>{button}</button></div>;
  return <TextForm name={name} hint={hint} onSave={(text) => void add(text)} onCancel={() => setOpen(false)} />;
}
