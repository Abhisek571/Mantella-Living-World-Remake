import { Gameplay } from "../../settings/Gameplay";
import { useAsk } from "../../api/hooks";
import type { Deals as DealsData } from "../../api/types";
import { Page } from "../../layout/Page";
import { Switches } from "../../settings/Switches";
import { Box } from "../../shared/Box";
import { Lines, toPerson } from "../../shared/Lines";
import { Empty, Loaded } from "../../shared/Loaded";
import { PagedRows } from "../../shared/PagedRows";
import { Row } from "../../shared/Row";
import { ModuleNote } from "../companions/modules";

export function Deals() {
  const deals = useAsk<DealsData>("deals");
  return (
    <Page name="Deals" about="Who owes gold to whom, your bounties, your jobs, and what NPCs keep for you. The game keeps all of it, so nobody forgets or invents a debt. This page only shows it: deals are made in a talk in Skyrim.">
      <Loaded of={deals} lines={5}>
        {({ debts, kept, jobs, bounties }) => <div className="cols">
          <div>
            <Box name="Debts" about="Gold you owe NPCs, and gold they owe you. Late ones are on top. Click a name to open that NPC.">
              {!!debts.length && <Totals debts={debts} />}
              {debts.length === 0 && <Empty>Nobody owes anybody anything.</Empty>}
              <PagedRows items={[...debts].sort((a, b) => Number(b.late) - Number(a.late))}>
                {(debt) => (
                  <Row key={debt.id} id={debt.id} name={debt.text} tone={debt.late ? "bad" : undefined} to={toPerson(debt.person_id)}>
                    {debt.state}
                  </Row>
                )}
              </PagedRows>
              <p className="soft small">
                You cannot add a debt on this page. Make one in a talk in Skyrim: say it (“Lend me 200 gold until Sundas.”), pick Make a deal on the action wheel, or type it starting with deal:, for example “deal: I owe Belethor 250 gold in 3 days”.
              </p>
              <ModuleNote explain id="world" name="World" does="Debts, deals and bounties" />
            </Box>
            <Box name="Jobs" about="Work you agreed to do in a talk, and jobs you took from a notice board.">
              <Lines items={jobs} empty="No open jobs. Agree on one in a talk, for example: “I will bring you 10 iron ore for 150 gold.”" />
              <ModuleNote id="missives" name="Missives" does="Jobs from notice boards" needs="the Missives mod" />
            </Box>
        </div>
        <div>
          <Box name="Bounties" about="What the guards of each hold want from you. To clear one, talk to a guard of that hold: pay, or try to settle it in the talk.">
            {!!bounties.length && <strong>Total bounty {bounties.reduce((sum, item) => sum + item.gold, 0)} gold</strong>}
            {bounties.length === 0
              ? <Row name="Every hold" tone="ok">No bounty</Row>
              : <PagedRows items={bounties}>{({ hold, gold }) => <Row key={hold} name={hold} tone={gold > 0 ? "bad" : "ok"}>{gold > 0 ? `${gold} gold bounty` : "No bounty"}</Row>}</PagedRows>}
          </Box>
          <Box name="Safekeeping" about="Things an NPC holds for you.">
            <Lines items={kept} empty="Nobody holds anything for you. Hand them an item in a talk and say: “Keep this safe for me.”" />
          </Box>
          <Gameplay group="Work and quests" />
          <Switches page="deals" />
        </div>
        </div>}
      </Loaded>
      {deals.error && <Switches page="deals" />}
    </Page>
  );
}

/** The ledger supplies sentences. Only count amounts with an explicit player direction. */
function loanTotals(debts: DealsData["debts"]) {
  let owe = 0;
  let owed = 0;
  let excluded = 0;
  for (const { text, yours } of debts) {
    const match = (yours ? /^You owe .+? ([\d,]+) gold\b/i : /^.+? owes you ([\d,]+) gold\b/i).exec(text);
    if (!match) { excluded++; continue; }
    const amount = Number(match[1]!.replaceAll(",", ""));
    if (yours) owe += amount;
    else owed += amount;
  }
  return { owe, owed, excluded };
}

function Totals({ debts }: Pick<DealsData, "debts">) {
  const { owe, owed, excluded } = loanTotals(debts);
  return <>
    <div className="filter-bar"><strong>You owe {owe} gold</strong><strong>Owed to you {owed} gold</strong><span>{debts.filter(d => d.late).length} overdue</span></div>
    {excluded > 0 && <p>Totals exclude {excluded} entries without a clear player amount.</p>}
  </>;
}
