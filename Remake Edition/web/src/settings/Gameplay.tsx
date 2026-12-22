import { useSettings } from "../api/hooks";
import { Box } from "../shared/Box";
import { SettingRow } from "./SettingRow";

const groups = {
  "Conversation frequency": ["MLW_Chattiness", "MLWW_BanterOn", "MLWW_BanterChance", "MLWW_InitiativeOn", "MLW_QuietScenes", "MLW_QuietLoads", "MLW_QuietSeconds", "MLW_NeverForceStart"],
  "Battle reports": ["MLWW_BattleOn", "MLWW_BattleBystanders", "MLWW_BattleHours"],
  "In-game controls": ["MLW_ActionHud", "MLW_SetupPowerOn", "MLW_SetupReminder"],
  "Work and quests": ["MLWQ_On", "MLWQ_AllowWork", "MLWQ_AllowService", "MLWQ_AskQuestLines", "MLWQ_JournalFacts", "MLWQ_FollowerObjective", "MLWQ_PrivateGuild", "MLWQ_GreetingFollowUp"],
  "Relationship changes": ["MRB_StandingDown"],
  "NPC knowledge": ["hub.knowledge_mode"],
};

const keys = (group: keyof typeof groups) => groups[group].map(key => key.includes(".") ? key : "mcm." + key);
export const everyday = new Set(Object.keys(groups).flatMap(group => keys(group as keyof typeof groups)));

const labels: Record<string, string> = {
  "mcm.MLW_QuietScenes": "Pause chatter during scenes",
  "mcm.MLW_QuietLoads": "Pause chatter after loading",
  "mcm.MLWW_BanterChance": "Party reaction chance",
  "mcm.MLWW_InitiativeOn": "NPCs can approach you",
};

export function Gameplay({ group }: { group: keyof typeof groups }) {
  const settings = useSettings();
  const items = keys(group).flatMap(id => settings.data?.items.filter(s => s.id === id && s.shown && !s.hidden) ?? []);
  if (!items.length) return null;
  return (
    <Box name={group} about="Changes save automatically. Game menu settings apply after the next loading screen.">
      {items.map(setting => <SettingRow key={setting.id} setting={{ ...setting, name: labels[setting.id] ?? setting.name }} />)}
    </Box>
  );
}
