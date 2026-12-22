import type { Levels, Own } from "../../api/types";
import { Field, Pick } from "../../shared/inputs";
import { PickOrType } from "../../shared/PickOrType";
import { capital } from "../../shared/Lines";
import { TickRow } from "../../shared/TickRow";
import { BACKGROUND, JOBS, LEVEL_NAMES, LEVEL_WORDS, type OwnForm } from "./ownFields";

const FROM_THE_GAME = { value: "", label: "Let the game decide" };
const AVERAGE = "default"; // the server's word for someone with no special knowledge
const MOST = LEVEL_WORDS.length - 1;

type Props = { own: Own; form: OwnForm; change: (part: Partial<OwnForm>) => void };

const PERSONALITIES = [
  { label: "Cheerful optimist", value: "Looks for the good in others and lifts spirits with a joke." },
  { label: "Ambitious rival", value: "Wants recognition and treats every challenge as a chance to prove superiority." },
  { label: "Shy confidant", value: "Listens closely, keeps secrets and opens up slowly." },
  { label: "Suspicious outsider", value: "Demands evidence and expects a hidden price behind favors." },
  { label: "Loyal protector", value: "Protects friends, keeps promises and refuses to abandon anyone in danger." },
  { label: "Pragmatic mercenary", value: "Expects fair pay, weighs the risks and refuses to work for free." },
  { label: "Compassionate healer", value: "Offers aid even to enemies and avoids violence whenever possible." },
  { label: "Curious scholar", value: "Seeks forgotten knowledge, questions rumors and refuses to destroy rare books." },
  { label: "Cautious survivor", value: "Trusts slowly, keeps supplies in reserve and always looks for a way out." },
];

/** Presets update individual fields in the draft. The bio and other choices stay intact. */
export function QuickChoices({ own, form, change }: Props) {
  const kinds = (own.choices?.levels_like ?? []).map((kind) => ({ value: kind, label: kind === AVERAGE ? "An average person" : capital(kind) }));
  const pick = (kind: string) => change({ levels_like: kind, levels: own.choices?.levels_of?.[kind] ?? null });
  const custom = form.values && !PERSONALITIES.some(item => item.value === form.values);
  return (
    <section className="group open-group">
      <h3>Character traits</h3>
      <div className="fields">
        <label className="field"><b>Personality preset</b>
          <Pick name="Personality preset" value={form.values} onChange={(values) => change({ values })}
            options={[FROM_THE_GAME, ...(custom ? [{ value: form.values, label: "Custom" }] : []), ...PERSONALITIES]} />
        </label>
        <div className="field"><b>Job</b>
          <PickOrType name="Job" hint="Their occupation" empty={FROM_THE_GAME.label} groups={JOBS} value={form.role} onChange={(role) => change({ role })} />
        </div>
        <label className="field"><b>Knows as much as</b>
          <Pick name="Knows as much as" value={form.levels_like} options={[FROM_THE_GAME, ...kinds]} onChange={pick} />
        </label>
      </div>
      <Field name="Values and limits" lines={2} hint="Helps the poor. Will not steal." note="Choosing a personality replaces this text. Edit it to make it your own." value={form.values} onChange={(values) => change({ values })} />
    </section>
  );
}

export function Personality({ form, change }: Omit<Props, "own">) {
  return (
    <Field
      name="Always true" lines={2} hint="Her brother drowned at Dawnstar." note="Facts that no talk can ever change. Write each one on its own line."
      value={form.always_true} onChange={(always_true) => change({ always_true })}
    />
  );
}

export function Background({ own, form, change }: Props) {
  const ages = (own.choices?.age ?? []).map((age) => ({ value: age, label: capital(age) }));
  const fields = (identity: boolean) => BACKGROUND.filter(({ id }) => ["race", "sex"].includes(id) === identity)
    .map(({ id, name, hint, choices }) => choices
      ? (
        <div key={id} className="field" data-row={name}>
          <b>{name}</b>
          <PickOrType name={name} hint={hint} empty={FROM_THE_GAME.label} groups={choices} value={form[id]} onChange={(text) => change({ [id]: text })} />
        </div>
      )
      : <Field key={id} name={name} hint={hint} value={form[id]} onChange={(text) => change({ [id]: text })} />);
  return (
    <>
      <details className="group">
        <summary><h3>Background</h3><span className="soft">Race, sex and age</span></summary>
        <div className="fields">
          {fields(true)}
          <label className="field"><b>Age</b><Pick name="Age" value={form.age} options={[FROM_THE_GAME, ...ages]} onChange={(age) => change({ age })} /></label>
        </div>
      </details>
      <details className="group">
        <summary><h3>Likes and beliefs</h3><span className="soft">What they like, their religion and their side in the war</span></summary>
        <div className="fields">{fields(false)}</div>
        <TickRow name="You can change their mind" on={form.talks_may_change} onChange={(talks_may_change) => change({ talks_may_change })}>
          Their likes, religion and opinions can shift as you talk. Untick it to keep them as they are here.
        </TickRow>
      </details>
    </>
  );
}
/** Fine-tune the starting levels from the knowledge preset. */
export function Knowledge({ own, form, change }: Props) {
  const shown = form.levels ?? own.levels_now;
  const set = (level: keyof Levels, value: number) => shown && change({ levels: { ...shown, [level]: value }, levels_like: form.levels_like || AVERAGE });
  return (
    <details className="group">
      <summary><h3>Knowledge</h3><span className="soft">What they can and cannot tell you about</span></summary>
      {shown && (
        <div className="levels">
          {(Object.keys(LEVEL_NAMES) as (keyof Levels)[]).map((level) => (
            <label key={level}>
              <span>{LEVEL_NAMES[level]}</span>
              <input
                type="range" min={1} max={MOST} value={shown[level]} aria-label={LEVEL_NAMES[level]} aria-valuetext={LEVEL_WORDS[shown[level]]}
                onChange={(event) => set(level, Number(event.target.value))}
              />
              <small className="soft">{LEVEL_WORDS[shown[level]]}</small>
            </label>
          ))}
        </div>
      )}
    </details>
  );
}
