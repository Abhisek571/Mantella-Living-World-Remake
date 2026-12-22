import { useState } from "react";
import { Pick } from "../../shared/inputs";
import { JOBS } from "./ownFields";
import "./details.css";

const SKIP = { value: "", label: "Leave unchanged" };
const occupations = JOBS.flatMap(group => group.choices).map(({ label }) => [
  label, `Works as ${/^[aeiou]/i.test(label) ? "an" : "a"} ${label.toLowerCase()}.`,
]);

const background = {
  Background: { "Village upbringing": "Grew up in a small farming village.", "City upbringing": "Grew up among merchants in a busy city.", "On the road": "Spent childhood travelling with a caravan." },
  Occupation: Object.fromEntries(occupations),
  Appearance: { "Weathered": "Has a weathered face and calloused hands.", "Well dressed": "Wears carefully tailored clothes.", "Road worn": "Wears a patched cloak and battered boots." },
  Personality: { "Curious": "Asks questions and seeks out unfamiliar places.", "Loyal": "Stands by friends through hardship.", "Ambitious": "Seeks influence and a chance to prove themselves." },
};

const common = {
  "Speaking style": { "Blunt": "Speaks plainly and gets to the point.", "Formal": "Uses polite titles and careful phrasing.", "Sarcastic": "Often answers with dry, sarcastic humor.", "Reserved": "Speaks only when there is something worth saying.", "Poetic": "Favors vivid imagery and old sayings." },
  Temperament: { "Calm": "Keeps a level head under pressure.", "Cheerful": "Finds something to enjoy even on bad days.", "Impatient": "Gets restless during delays.", "Suspicious": "Questions other people's motives." },
  Principles: { "Merciful": "Spares lives whenever possible.", "Honorable": "Keeps promises even when it hurts.", "Pragmatic": "Judges choices by their consequences.", "Ruthless": "Puts personal goals ahead of others' comfort." },
  "First impressions": { "Friendly": "Welcomes strangers warmly.", "Distant": "Keeps newcomers at arm's length.", "Protective": "Looks out for companions in danger.", "Professional": "Keeps dealings courteous and focused on business." },
  "Conversation length": { "Brief": "Prefers short answers.", "Detailed": "Explains the reasoning behind decisions.", "Talkative": "Often tells stories and asks follow-up questions." },
};
const playerChoices = { ...background, ...common };

type Props = { field: "description" | "bio"; text: string; onAdd: (next: string) => void };

/** Compose plain prose using local suggestions. Only the editable text is sent on Save. */
export function CharacterDetails({ field, text, onAdd }: Props) {
  const [picked, setPicked] = useState<Record<string, string>>({});
  const player = field === "description";
  const fields = Object.entries(player ? playerChoices : common);
  const preview = fields.map(([key]) => picked[key]).filter(line => line && !text.includes(line)).join(" ");
  const apply = () => {
    onAdd([text, preview].filter(Boolean).join("\n"));
    setPicked({});
  };
  return (
    <details className="group character-details">
      <summary><b>{player ? "Build a description" : "Add roleplay details"}</b></summary>
      <p className="soft small">Choose details to add as editable text. These describe the character without changing game rules.</p>
      <div className="fields">
        {fields.map(([name, choices]) => (
          <label key={name} className="field">
            <b>{name}</b>
            <Pick name={name} value={picked[name] ?? ""} onChange={value => setPicked({ ...picked, [name]: value })}
              options={[SKIP, ...Object.entries(choices).map(([label, value]) => ({ label, value }))]} />
          </label>
        ))}
      </div>
      <p className="soft" aria-live="polite">{preview || "New details will appear here before you add them."}</p>
      <button type="button" className="btn" disabled={!preview} onClick={apply}>Add to {field}</button>
    </details>
  );
}
