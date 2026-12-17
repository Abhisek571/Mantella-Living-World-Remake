import type { Loading } from "../api/hooks";
import { Empty, Loaded } from "./Loaded";
import { Pager } from "./Pager";

type Item = { id: string; name: string; source?: string | null };
type Props = {
  what: string;
  text: string;
  onText: (text: string) => void;
  found: Loading<Item[]>;
  page: number;
  size: number;
  total: number;
  onPage: (page: number) => void;
  onPick: (item: Item) => void;
  current?: string;
};

/** Finds one thing in a long list: type a part of its name, pick it. */
export function Finder({ what, text, onText, found, page, size, total, onPage, onPick, current }: Props) {
  return (
    <div className="unfold finder">
      <input
        type="search" aria-label={`Find a ${what}`} placeholder={`Find a ${what}`} value={text} autoFocus
        onChange={(event) => onText(event.target.value)}
        onKeyDown={(event) => { if (event.key === "Enter") event.preventDefault(); }} // it stands inside a form at times
      />
      <Loaded of={found}>
        {(items) => <>
          {items.length === 0 && <Empty>No {what} with that name.</Empty>}
          <ul>
            {items.map((item) => (
              <li key={item.id}>
                <button type="button" aria-pressed={item.id === current} onClick={() => onPick(item)}>{item.name}{item.source && <small>{item.source}</small>}</button>
              </li>
            ))}
          </ul>
          <Pager page={page} size={size} total={total} onPage={onPage} />
        </>}
      </Loaded>
    </div>
  );
}
