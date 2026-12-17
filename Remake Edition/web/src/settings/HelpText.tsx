import type { ReactNode } from "react";

/** Draws the little Markdown that Mantella's explanations use: bold, code, links, lists. Never as HTML. */
export function HelpText({ text }: { text: string }) {
  return <div className="help-text">{text.split("\n").map(drawLine)}</div>;
}

const BULLET = /^\s*[-*]\s+/;

function drawLine(line: string, at: number): ReactNode {
  if (!line.trim()) return null;
  return BULLET.test(line) ? <p key={at} className="bullet">{drawWords(line.replace(BULLET, ""))}</p> : <p key={at}>{drawWords(line)}</p>;
}

// bold, code, link. A single * stays as it is: the explanations also use it as a plain sign
const MARKS = /\*\*(?<bold>[^*]+)\*\*|`(?<code>[^`]+)`|\[(?<name>[^\]]+)\]\((?<link>https?:[^)\s]+)\)/g;

function drawWords(text: string): ReactNode[] {
  const parts: ReactNode[] = [];
  let end = 0;
  for (const match of text.matchAll(MARKS)) {
    const { bold, code, name, link } = match.groups ?? {};
    parts.push(text.slice(end, match.index));
    if (bold) parts.push(<b key={match.index}>{bold}</b>);
    else if (code) parts.push(<code key={match.index}>{code}</code>);
    else parts.push(<a key={match.index} href={link} target="_blank" rel="noreferrer">{name}</a>);
    end = match.index + match[0].length;
  }
  return [...parts, text.slice(end)];
}
