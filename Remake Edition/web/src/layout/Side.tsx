import { useEffect, useRef, type KeyboardEvent } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router";
import { useWorldState } from "../api/hooks";
import { PAGES } from "../pages";
import { SEARCH_PATH, SECTIONS } from "../pages/page";
import { Icon } from "../shared/Icon";
import { ModeSwitch, useMode } from "./mode";
import { WorldPick } from "./WorldPick";

export function Side() {
  const { advanced } = useMode();
  const { pathname } = useLocation();
  const worlds = useWorldState().data?.worlds.length; // the box for the character takes room from the list
  const open = pageAt(pathname)?.section;
  const here = useRef<HTMLElement>(null);
  // the list can be longer than the screen, and is one long line on a phone: keep the open page in view
  useEffect(() => {
    here.current?.querySelector("[aria-current=page]")?.scrollIntoView?.({ block: "nearest", inline: "center" });
  }, [pathname, advanced, worlds]);

  return (
    <div className="side">
      <div className="side-inner">
        <div className="brand">Living World</div>
        <WorldPick />
        <ModeSwitch />
        <SearchBox />
        <nav ref={here} aria-label="Pages">
          {SECTIONS.map(({ id, name, icon }) => (
            <Link key={id} to={PAGES.find((page) => page.section === id)!.path} aria-current={id === open ? "page" : undefined}><Icon name={icon} />{name}</Link>
          ))}
        </nav>
      </div>
    </div>
  );
}

/** The page an address belongs to: "/people/lydia" is part of "/people". */
export const pageAt = (pathname: string) => PAGES.find((page) => page.path === `/${pathname.split("/")[1] ?? ""}`);

/** The pages of the open section, above the page. Nothing for a section with one page. In Basic no page of Advanced,
 * also not the one open by a link: that tab would only lead to the button that switches to Advanced. */
export function SectionTabs() {
  const { advanced } = useMode();
  const { pathname } = useLocation();
  const open = pageAt(pathname);
  const pages = PAGES.filter((page) => page.section === open?.section && (advanced || page.group !== "advanced"));
  if (!open || pages.length < 2) return null;
  return (
    <nav className="section-tabs" aria-label={SECTIONS.find(({ id }) => id === open.section)?.name}>
      {pages.map((page) => <Link key={page.path} to={page.path} aria-current={page === open ? "page" : undefined}>{page.name}</Link>)}
    </nav>
  );
}

function SearchBox() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const box = useRef<HTMLInputElement>(null);
  const before = useRef("/");
  const searching = pathname === SEARCH_PATH;
  if (!searching) before.current = pathname;

  useEffect(() => {
    const onKey = (event: globalThis.KeyboardEvent) => {
      const typing = event.target instanceof HTMLElement && /^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName);
      if (event.key !== "/" || typing) return;
      event.preventDefault();
      box.current?.focus();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const find = (text: string) => {
    if (!text) void navigate(before.current, { replace: true });
    else void navigate(`${SEARCH_PATH}?${new URLSearchParams({ q: text })}`, { replace: searching });
  };
  const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") find(""); };
  return (
    <input
      ref={box} type="search" className="find" placeholder="Search (press /)"
      aria-label="Search NPCs, memories and settings"
      value={searching ? (params.get("q") ?? "") : ""} onChange={(event) => find(event.target.value)} onKeyDown={onKey}
    />
  );
}
