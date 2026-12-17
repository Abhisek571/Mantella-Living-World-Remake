import { useDataProvider } from "@refinedev/core";
import { pathOf } from "../api/client";
import { useSave } from "../save/SaveProvider";
import { Row } from "./Row";

type Props = { name: string; to?: string; text: string; knows: boolean; news: string; person?: string | null; who: string; long?: boolean };

/** One NPC and one piece of news: whether they know it, and a button to change that. */
export function TellRow({ name, to, text, knows, news, person, who, long }: Props) {
  const provider = useDataProvider()();
  const save = useSave();
  const word = knows ? "Make them forget it" : "Tell them";
  const turn = (id: string) => {
    const set = (next: boolean) => provider.custom!({ url: `news/${pathOf(news)}/who/${pathOf(id)}`, method: "put", payload: { knows: next } });
    void save({ what: who, done: knows ? `${who} forgot it` : `${who} knows it now`, run: () => set(!knows), undo: () => set(knows) });
  };
  return (
    <Row
      name={name} to={to} long={long} tone={knows ? "ok" : undefined}
      act={person && <button type="button" className="btn" aria-label={`${word}: ${name}`} onClick={() => turn(person)}>{word}</button>}
    >
      {text}
    </Row>
  );
}
