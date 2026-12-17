import { Link } from "react-router";
import { useAsk } from "../../api/hooks";
import type { Companion, Companions as CompanionsData } from "../../api/types";
import { Page } from "../../layout/Page";
import { Switches } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { toPerson } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { PagedRows } from "../../shared/PagedRows";
import { Row } from "../../shared/Row";
import { tabPath } from "../people/tabs";
import { ModuleNote, useModuleOn } from "./modules";
import "./companions.css";

type Assignment = CompanionsData["plan"][number] & { id?: string };

const STATE_WORDS: Record<string, string> = {
  "With you": "Travels with you",
  "Waiting for you": "Waiting where you left them",
};

export function Companions() {
  const companions = useAsk<CompanionsData>("companions");
  const survival = useModuleOn("survival");
  return (
    <Page name="Followers" about="Who travels with you, how each one is doing, and the orders you gave them. This page only shows it: you give orders by talking to them in Skyrim.">
      <Loaded of={companions}>
        {(party) => <>
          <Box name="Your followers" about="A follower is an NPC who travels with you, vanilla followers such as Lydia too. Click a name to see who they are and what they remember.">
            {party.items.length === 0 && <Empty>Nobody travels with you right now. Ask an NPC in Skyrim to follow you, as in the normal game, and they show up here.</Empty>}
            <PagedRows items={party.items}>
              {(member) => <Follower key={member.id || member.name} member={member} survival={survival} />}
            </PagedRows>
          </Box>
          <BattlePlan party={party} />
        </>}
      </Loaded>
      <GiveOrders />
      <Switches page="companions" head="Party behaviour" />
    </Page>
  );
}

/** One follower: where they are, how they are, what they were told. Only lines the game has data for are shown. */
function Follower({ member, survival }: { member: Companion; survival: boolean }) {
  const { id, name, state, needs, note, bad, orders, fights } = member;
  const profile = toPerson(id);
  // Older servers send only `note`; there a hungry or hurt follower is marked `bad`. Newer ones copy the first need into `note`.
  const troubles = needs ?? (bad && note ? [note] : []);
  const story = note && !bad && !troubles.includes(note) ? note : null;
  return (
    <article className="party-member" aria-label={name}>
      <div className="party-status">
        <strong>{profile ? <Link to={profile}>{name}</Link> : name}</strong>
        <span className={state === "Dead" ? "bad" : "soft"}>{STATE_WORDS[state] ?? state}</span>
        {profile && <div className="party-links">
          <Link to={tabPath(id, "remembers")} aria-label={`Read ${name}’s memories`}>Read memories</Link>
          <Link to={tabPath(id, "yours")} aria-label={`Open ${name}’s override: bio and voice`}>Override: bio and voice</Link>
        </div>}
      </div>
      <dl className="party-facts">
        {(troubles.length > 0 || survival) && <>
          <dt>How they are</dt>
          <dd className={troubles.length > 0 ? "soon" : undefined}>{troubles.length > 0 ? troubles.join(". ") : "Fed, rested and unhurt, as far as the game knows."}</dd>
        </>}
        {orders && <><dt>Your orders</dt><dd>{orders}</dd></>}
        {fights && <><dt>In the next fight</dt><dd>{fights}</dd></>}
        {story && <><dt>On the road</dt><dd>{story}</dd></>}
      </dl>
    </article>
  );
}

function BattlePlan({ party }: { party: CompanionsData }) {
  const { plan, plan_text, plan_ends } = party;
  const empty = plan.length === 0 && !plan_text;
  return (
    <Box name="Battle plan" about="Who does what in the next fight, as you agreed in a talk.">
      {empty
        ? <Empty>No plan for the next fight. Agree on one in a talk, for example: “For the next fight, stay close to me and let the others hang back.” A plan ends after that fight, or after 12 hours in the game.</Empty>
        : <>
          {plan_text && <p>{plan_text}</p>}
          <PagedRows items={plan}>
            {({ name, part, id }: Assignment) => <Row key={id || name} name={name}>{part}</Row>}
          </PagedRows>
          {plan_ends && <p className="soft">{plan_ends}</p>}
        </>}
    </Box>
  );
}

/** How orders reach a follower, and which mods each kind of line on this page needs. */
function GiveOrders() {
  return (
    <Box name="Give orders" about="Talk to a follower in Skyrim and say what you want in your own words. They do it and remember it.">
      <dl className="party-orders">
        <dt>One follower</dt><dd>“Wait here.” They stay until you ask them to follow you again.</dd>
        <dt>The whole party</dt><dd>“Everyone, gather around me.” Followers waiting far away stay where they are.</dd>
        <dt>The next fight</dt><dd>“Use your bow and stay behind me.” It shows up under Battle plan.</dd>
      </dl>
      <ModuleNote explain id="followers" name="Followers" does="Orders, waiting and the battle plan" needs="Nether's Follower Framework (NFF). Orders and waiting also need Advanced Actions turned on in Mantella's settings" />
      <ModuleNote id="survival" name="Survival" does="Hunger, tiredness, cold and wounds" needs="Survival Mode for hunger, and Survival Mode Improved for cold and tiredness" />
    </Box>
  );
}
