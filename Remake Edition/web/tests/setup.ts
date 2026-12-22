import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";
import { setWorld } from "../src/api/client";

Element.prototype.scrollIntoView = () => undefined; // jsdom has no layout, so nothing to scroll

beforeEach(() => {
  localStorage.clear();
  localStorage.setItem("lw.started", "yes"); // the first start opens by itself only for new players
  sessionStorage.clear();
  setWorld(null);
  window.location.hash = "";
});
afterEach(cleanup);
