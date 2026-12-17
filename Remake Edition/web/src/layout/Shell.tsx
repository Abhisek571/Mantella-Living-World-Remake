import { useEffect, useRef } from "react";
import { Outlet, useLocation } from "react-router";
import { isClosed, useWorldState } from "../api/hooks";
import { OTHER_GUIDES } from "../pages";
import { FIRST_START_PATH, SEARCH_PATH } from "../pages/page";
import { Broken } from "./Broken";
import { HelpPanel } from "./HelpPanel";
import { Loaded } from "../shared/Loaded";
import { Page } from "./Page";
import { pageAt, SectionTabs, Side } from "./Side";
import { useWorld } from "./world";

export function Shell() {
  const { pathname } = useLocation();
  const main = useRef<HTMLElement>(null);
  const top = `/${pathname.split("/")[1] ?? ""}`;
  const page = pageAt(pathname);
  const state = useWorldState();
  const { known, turn } = useWorld();
  const ofSave = page?.group !== "setup" && top !== FIRST_START_PATH; // the setup is the same for every save

  useEffect(() => {
    main.current?.scrollTo?.(0, 0);
    window.scrollTo?.(0, 0);
    if (top !== SEARCH_PATH) main.current?.focus({ preventScroll: true }); // while searching the focus stays in the search box
  }, [top]);

  return (
    <div className="shell">
      <a className="skip" href="#main" onClick={(event) => { event.preventDefault(); main.current?.focus(); }}>Skip to the page</a>
      <Side />
      <main id="main" ref={main} tabIndex={-1}>
        <Connection lives={page?.group === "living"} />
        <SectionTabs />
        <Broken key={ofSave ? `${top} ${turn}` : top}>
          {!ofSave || known ? <Outlet /> : <Page name={page?.name ?? "Living World"}><Loaded of={{ ...state, data: undefined }}>{() => null}</Loaded></Page>}
        </Broken>
      </main>
      <HelpPanel guide={page?.guide ?? OTHER_GUIDES[top]} />
    </div>
  );
}

/** Says when Mantella is closed, or when the game is and the page shows the last known state. */
function Connection({ lives }: { lives: boolean }) {
  const { data, error } = useWorldState();
  if (isClosed(error)) {
    return (
      <div className="bar" role="alert">
        <b>Mantella is not running.</b> Start Skyrim from your mod manager, or start Mantella.exe. This page comes back by itself.
      </div>
    );
  }
  if (lives && data && !data.game.connected) {
    return <div className="bar calm" role="status">Skyrim is not running. This shows how things were when you last played.</div>;
  }
  return null;
}
