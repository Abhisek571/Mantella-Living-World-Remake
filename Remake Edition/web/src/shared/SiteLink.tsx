/** A link to a website outside, opened in a tab of its own. */
export const SiteLink = ({ site }: { site: string }) => <a href={`https://${site}`} target="_blank" rel="noreferrer">{site}</a>;
