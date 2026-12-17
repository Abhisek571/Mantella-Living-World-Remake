import { useMode } from "../layout/mode";

const NEARLY_FULL = 0.8;

/** How full the room is, in tokens. Basic only says so when it is nearly full. */
export function Meter({ what, used, room, full }: { what: string; used?: number; room?: number; full: string }) {
  const { advanced } = useMode();
  if (used === undefined || !room) return null;
  if (!advanced) return used / room > NEARLY_FULL ? <p className="soon">{full}</p> : null;
  return (
    <div className="room">
      <span>{what}</span>
      <meter aria-label={what} min={0} max={room} value={Math.min(used, room)} />
      <span className="soft">{used} of {room} tokens</span>
    </div>
  );
}
