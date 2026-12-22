/** Where a player gets a key, for the services that have a website. */
const SITES: Record<string, string> = {
  "Claude (Anthropic)": "platform.claude.com",
  OpenAI: "platform.openai.com", // speech to text and voices
  "Hugging Face": "huggingface.co", // the sign-in that copies voices
};
/** The page of each website where a player makes a key. */
const KEY_PAGES: Record<string, string> = {
  "Claude (Anthropic)": "platform.claude.com/settings/keys",
  OpenAI: "platform.openai.com/api-keys",
  "Hugging Face": "huggingface.co/settings/tokens",
};
export const keyPageOf = (service: string): string | undefined => KEY_PAGES[service];
/** The one model service Living World offers: direct, with Anthropic's prompt cache. */
export const CLAUDE = "Claude (Anthropic)";
export const siteOf = (service: string): string | undefined => SITES[service];

/** Claude's model families by name, from fastest and cheapest to best and dearest. */
const MODEL_KINDS: [RegExp, string][] = [
  [/haiku/i, "Haiku: the fastest and cheapest. Fine for short everyday talks."],
  [/sonnet/i, "Sonnet: richer answers at a middle price. The usual pick."],
  [/opus/i, "Opus: the best writing, but the slowest and the dearest."],
];
/** The text of the first pattern that fits the name; "" when none does. For notes on services and models by their name. */
export const noteFor = (notes: [RegExp, string][], name: string): string => notes.find(([kind]) => kind.test(name))?.[1] ?? "";
/** What a Claude model is like for a player, by its name; "" for a model that is none of the three. */
export const modelNote = (model: string): string => noteFor(MODEL_KINDS, model);
