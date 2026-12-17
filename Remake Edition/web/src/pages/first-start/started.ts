/** Remembers in this browser that the first start was seen, so it opens by itself only once. */
const PLACE = "lw.started";
export const wasStarted = (): boolean => localStorage.getItem(PLACE) !== null;
export const setStarted = (): void => localStorage.setItem(PLACE, "yes");
