import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { useSettings, useSwitches, usePages } from "../../api/hooks";
import type { PersonSummary, Setting } from "../../api/types";
import { Page } from "../../layout/Page";
import { headOf } from "../../settings/rules";
import { SettingRow } from "../../settings/SettingRow";
import { SwitchRow } from "../../settings/Switches";
import { personPath } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { FEW, MANY, PagedRows } from "../../shared/PagedRows";
import { Pager } from "../../shared/Pager";
import { Row } from "../../shared/Row";
import { PAGES } from "..";
import { inPlainWords } from "../../text/switches";
import { useMode } from "../../layout/mode";
import { tabPath } from "../people/tabs";
import { findPages, findSettings, findSwitches, wordsOf } from "./find";

const TYPING_PAUSE_MS = 250;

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
      {people.total > 0 && people.data && <section>
        <h2>NPCs and memories</h2>
        {people.data.map((one) => <Row key={one.id} name={one.name} to={one.hit ? tabPath(one.id, "remembers") : personPath(one.id)}>{one.hit ?? one.who}</Row>)}
        <Pager page={peoplePage} size={FEW} total={people.total} onPage={setPeoplePage} />
      </section>}
      {pages.length > 0 && <section>
        <h2>Pages</h2>
        {pages.map((page) => <Row key={page.path} name={page.name} to={page.path}>{page.guide.head}</Row>)}
      </section>}
      {choices.length > 0 && <section>
        <h2>Settings</h2>
        <PagedRows items={choices}>{(one) => <SwitchRow key={one.id} one={one} />}</PagedRows>
      </section>}
      {settings.error && <Loaded of={settings}>{() => null}</Loaded>}
      {found.length > 0 && <FoundSettings key={text} found={found} />}
    </Page>
  );
}

/** Mantella's own settings are technical, so Basic only says that there are some. */
function FoundSettings({ found }: { found: Setting[] }) {
  const { advanced } = useMode();
  const [open, setOpen] = useState(false);
  if (!advanced && !open) {
    const some = found.length === 1 ? "1 advanced setting also matches." : `${found.length} advanced settings also match.`;
    return <p className="soft">{some} <button type="button" className="link" onClick={() => setOpen(true)}>Show {found.length === 1 ? "it" : "them"}</button></p>;
  }
  return (
    <section>
      <h2>Mantella settings</h2>
      <p className="soft">{found.length} found, best first.</p>
      <PagedRows items={found} size={MANY}>{(setting) => <SettingRow key={setting.id} setting={setting} where={placeOf(setting)} />}</PagedRows>
    </section>
  );
}

/** "Voice, Text-to-Speech: Iodine": several settings have the same name. */
function placeOf(setting: Setting): string {
  const page = PAGES.find((one) => one.id === setting.page)?.name;
  const head = headOf(setting);
  return page && page !== head ? `${page}, ${head}` : head;
}

/** The text once the player stops typing, so the server is not asked for every letter. */
function useSettled(text: string): string {
  const [settled, setSettled] = useState(text);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(text), TYPING_PAUSE_MS);
    return () => clearTimeout(timer);
  }, [text]);
  return settled;
}
