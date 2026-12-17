import { expect, it } from "vitest";
import { roleIcon } from "../src/shared/Icon";

it("shows what an NPC does, from the words the server gives", () => {
  const said = ["Guard of Whiterun Hold", "Housecarl, Whiterun", "Innkeeper, Riverwood", "Court wizard, Whiterun", "Jarl of Whiterun", "Farmer", "Khajiit", "Nord", null];
  expect(said.map(roleIcon)).toEqual(["shield", "sword", "tankard", "magic", "crown", "wheat", "claw", "person", "person"]);
});
