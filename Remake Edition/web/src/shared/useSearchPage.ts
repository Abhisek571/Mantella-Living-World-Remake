import { useEffect, useState } from "react";

const TYPING_PAUSE_MS = 250;

/** Wait for a typing pause before asking the local server for another result set. */
export function useSettled(text: string): string {
  const [settled, setSettled] = useState(text);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(text), TYPING_PAUSE_MS);
    return () => clearTimeout(timer);
  }, [text]);
  return settled;
}

/** Keep the input responsive and restart paging when the search changes. */
export function useSearchPage() {
  const [query, setText] = useState("");
  const [page, setPage] = useState(1);
  const q = useSettled(query.trim());
  const filters: Record<string, string> = q ? { q } : {};
  function setQuery(value: string) {
    setText(value);
    setPage(1);
  }
  return { page, setPage, query, setQuery, filters };
}
