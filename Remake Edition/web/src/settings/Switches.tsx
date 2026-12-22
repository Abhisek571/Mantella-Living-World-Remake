import { useDataProvider } from "@refinedev/core";
import { useSwitches } from "../api/hooks";
import type { Switch } from "../api/types";
import { useMode } from "../layout/mode";
import { useSaved } from "../save/useSaved";
import { inPlainWords } from "../text/switches";
import { Box } from "../shared/Box";
import { Loaded } from "../shared/Loaded";
import { MANY, PagedRows } from "../shared/PagedRows";
import { TickRow } from "../shared/TickRow";

/** Living World's own choices for a page. Basic shows the ones that matter most. */
export function Switches({ page, head = "Settings" }: { page: string; head?: string }) {
  const switches = useSwitches();
  const { advanced } = useMode();
  const mine = switches.data?.items.filter((one) => one.page === page).map(inPlainWords).filter((one) => advanced || one.basic);
  if (mine?.length === 0) return null;
  return (
    <Box name={head} about="Saves automatically. Changes take effect after the next loading screen.">
      <Loaded of={switches}>{() => mine && <PagedRows items={mine} size={MANY}>{(one) => <SwitchRow key={one.id} one={one} />}</PagedRows>}</Loaded>
    </Box>
  );
}

export function SwitchRow({ one }: { one: Switch }) {
  const provider = useDataProvider()();
  const { shown, change } = useSaved(one.on, one.name, (on) => provider.update({ resource: "switches", id: one.id, variables: { on } }));
  return <TickRow name={one.name} on={shown} onChange={(on) => void change(on)}>{one.help}</TickRow>;
}
