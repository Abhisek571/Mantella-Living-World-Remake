import { PromptDrafts } from "./settings/PromptDrafts";
import { Refine } from "@refinedev/core";
import routerProvider from "@refinedev/react-router";
import { HashRouter, Route, Routes } from "react-router";
import { dataProvider } from "./api/dataProvider";
import { shouldRetry } from "./api/hooks";
import { ModeProvider } from "./layout/mode";
import { PanelProvider } from "./layout/HelpPanel";
import { Shell } from "./layout/Shell";
import { WorldProvider } from "./layout/world";
import { PAGES } from "./pages";
import { FirstStart } from "./pages/first-start/FirstStart";
import { OnlyAdvanced } from "./pages/mantella/MantellaPage";
import { FIRST_START_PATH, SEARCH_PATH } from "./pages/page";
import { AddPersonPage } from "./pages/people/People";
import { Search } from "./pages/search/Search";
import { Today } from "./pages/today/Today";
import { SaveProvider } from "./save/SaveProvider";

const FRESH_FOR_MS = 5_000;
const RESOURCES = PAGES.map(({ id, path, name }) => ({ name: id, list: path, meta: { label: name } }));
const OPTIONS = {
  disableTelemetry: true,
  disableRouteChangeHandler: true,
  // asks again when the player comes back from the game to this page
  reactQuery: { clientConfig: { defaultOptions: { queries: { retry: shouldRetry, staleTime: FRESH_FOR_MS, refetchOnWindowFocus: "always" as const, networkMode: "always" as const } } } },
};

/** The address has a # in it: Mantella then only has to serve one file, whatever page is open. */
export function App() {
  return (
    <HashRouter>
      <Refine dataProvider={dataProvider} routerProvider={routerProvider} resources={RESOURCES} options={OPTIONS}>
        <ModeProvider>
          <SaveProvider>
            <PanelProvider>
              <WorldProvider><PromptDrafts><Pages /></PromptDrafts></WorldProvider>
            </PanelProvider>
          </SaveProvider>
        </ModeProvider>
      </Refine>
    </HashRouter>
  );
}

function Pages() {
  return (
    <Routes>
      <Route element={<Shell />}>
        {PAGES.map(({ path, name, group, View }) => (
          <Route key={path} path={path} element={group === "advanced" ? <OnlyAdvanced name={name}><View /></OnlyAdvanced> : <View />} />
        ))}
        <Route path="/people/new" element={<AddPersonPage />} />
        <Route path="/people/:id" element={<PeoplePage />} />
        <Route path={FIRST_START_PATH} element={<FirstStart />} />
        <Route path={SEARCH_PATH} element={<Search />} />
        <Route path="*" element={<Today />} />
      </Route>
    </Routes>
  );
}

const PeoplePage = PAGES.find((page) => page.id === "people")!.View;
