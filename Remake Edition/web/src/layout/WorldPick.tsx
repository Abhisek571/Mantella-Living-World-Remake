import { useWorldState } from "../api/hooks";
import { Pick } from "../shared/inputs";
import { useWorld } from "./world";

/** Which player character the page shows. Only there when the player has more than one. */
export function WorldPick() {
  const { data } = useWorldState();
  const { world, pick } = useWorld();
  if (!data || data.worlds.length < 2) return null;
  return (
    <div className="world">
      <span className="soft small">Character</span>
      <Pick name="Character" value={world ?? ""} options={data.worlds.map(({ id, name }) => ({ value: id, label: name }))} onChange={pick} />
    </div>
  );
}
