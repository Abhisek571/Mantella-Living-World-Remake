import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router";
import { PAGES } from "../pages";
import { SEARCH_PATH, SECTIONS } from "../pages/page";
import { ModeSwitch, useMode } from "./mode";
import { WorldPick } from "./WorldPick";

/** The side menu: the search, every page under the head of its section, and at the bottom which character and how much to show.
 * In Basic no page of Advanced. In a narrow window the pages open with a button. */
export function Side() {
  const { advanced } = useMode();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const here = pageAt(pathname);
  useEffect(() => setOpen(false), [pathname]);
  return (
    <div className="side">
      <div className="brand">Living World</div>
      <button type="button" className="btn menu" aria-expanded={open} onClick={() => setOpen(!open)}>Menu</button>
      <SearchBox />
      <nav aria-label="Pages" className={open ? "open" : undefined}>
        {SECTIONS.map(({ id, name }) => (
          <div key={id} role="group" aria-label={name}>
            {id !== "home" && <span className="nav-head" aria-hidden="true">{name}</span>}
            {PAGES.filter((page) => page.section === id && (advanced || page.group !== "advanced")).map((page) => (
              <Link key={page.path} to={page.path} aria-current={page === here ? "page" : undefined}>{page.name}</Link>
            ))}
          </div>
        ))}
      </nav>
      <div className="side-end">
        <WorldPick />
        <ModeSwitch />
      </div>
    </div>
  );
}

/** The page an address belongs to: "/people/lydia" is part of "/people". */
export const pageAt = (pathname: string) => PAGES.find((page) => page.path === `/${pathname.split("/")[1] ?? ""}`);

function SearchBox() {
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  const [params] = useSearchParams();
  const box = useRef<HTMLInputElement>(null);
  const before = useRef("/");
  const searching = pathname === SEARCH_PATH;
  if (!searching) before.current = pathname + search;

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
