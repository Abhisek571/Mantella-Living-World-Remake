import { useSettled } from "../../shared/useSearchPage";
import { everyday } from "../../settings/Gameplay";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { useSettings, useSwitches, usePages } from "../../api/hooks";
import type { PersonSummary, Setting } from "../../api/types";
import { Page } from "../../layout/Page";
import { sectionOf, topicOf } from "../../settings/topics";
import { SettingRow } from "../../settings/SettingRow";
import { SwitchRow } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { personPath } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW, MANY, PagedRows } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { Row } from "../../shared/Row";
import { PAGES } from "..";
import { inPlainWords } from "../../text/switches";
import { useMode } from "../../layout/mode";
import { viewPath } from "../people/views";
import { findPages, findSettings, findSwitches, wordsOf } from "./find";

export function Search() {
  const [params] = useSearchParams();
  const text = params.get("q") ?? "";
  const settled = useSettled(text);
  const words = wordsOf(text);
  const settings = useSettings();
  const switches = useSwitches();
  const [peoplePage, setPeoplePage] = useState(1);
  useEffect(() => setPeoplePage(1), [settled]);
  const people = usePages<PersonSummary>("people", peoplePage, FEW, { q: settled }, settled.trim() !== "");

  const pages = findPages(PAGES, words).slice(0, FEW);
  const choices = findSwitches((switches.data?.items ?? []).map(inPlainWords), words);
  const found = findSettings(settings.data?.items ?? [], words);
  const waiting = settings.loading || switches.loading || people.loading || settled !== text;
  const nothing = !waiting && !pages.length && !choices.length && !found.length && !people.total;

  return (
    <Page name="Search" about={`NPCs, memories, pages and settings for "${text}"`}>
      {nothing && <Empty>Nothing found. Try another word, or a shorter one.</Empty>}
      {people.error && <Loaded of={people}>{() => null}</Loaded>}
      {people.total > 0 && people.data && <Box name="NPCs and memories" about="NPCs whose name or memories fit. Click a name to open that NPC.">
        {people.data.map((one) => <Row key={one.id} name={one.name} to={one.hit ? viewPath(one.id, "remembers") : personPath(one.id)}>{one.hit ?? one.who}</Row>)}
        <Pager page={peoplePage} size={FEW} total={people.total} onPage={setPeoplePage} />
      </Box>}
      {pages.length > 0 && <Box name="Pages" about="Pages that fit what you typed.">
        {pages.map((page) => <Row key={page.path} name={page.name} to={page.path}>{page.guide.head}</Row>)}
      </Box>}
      {choices.length > 0 && <Box name="Settings" about="Living World's own switches. The game takes a change after the next loading screen.">
        <PagedRows items={choices}>{(one) => <SwitchRow key={one.id} one={one} />}</PagedRows>
      </Box>}
      {settings.error && <Loaded of={settings}>{() => null}</Loaded>}
      {found.length > 0 && <FoundSettings key={text} found={found} />}
    </Page>
  );
}

/** Mantella's own settings are technical, so Basic only says that there are some. */
function FoundSettings({ found }: { found: Setting[] }) {
  const { advanced } = useMode();
  const [open, setOpen] = useState(false);
  const visible = advanced || open ? found : found.filter(one =>
    everyday.has(one.id) || ["language", "advanced_actions_enabled", "actions_one_on_one", "actions_group", "actions_shout"].includes(one.id));
  const more = found.length - visible.length;
  return <>
    {!!visible.length && <Box name="Mantella settings" about={visible.length + " found, best first."}>
      <PagedRows items={visible} size={MANY}>{(setting) => <SettingRow key={setting.id} setting={setting} where={placeOf(setting)} />}</PagedRows>
    </Box>}
    {more > 0 && <p className="soft">{more === 1 ? "1 advanced setting also matches." : more + " advanced settings also match."} <button type="button" className="link" onClick={() => setOpen(true)}>Show {more === 1 ? "it" : "them"}</button></p>}
  </>;
}

/** "Voice, Text-to-Speech: Iodine": several settings have the same name. */
function placeOf(setting: Setting): string {
  const page = PAGES.find((one) => one.id === setting.page)?.name;
  if (setting.page === "other") return topicOf(setting);
  const head = sectionOf(setting);
  return page && page !== head ? `${page}, ${head}` : head;
}
