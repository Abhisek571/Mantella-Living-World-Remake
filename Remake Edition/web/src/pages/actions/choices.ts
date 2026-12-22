const NAMES: Record<string, string> = {
  Emote: "Dance and gestures", LeadTo: "Lead the way", TravelTo: "Travel to a place", CancelTravel: "Stop travelling",
  CastSpell: "Cast a spell", Brawl: "Start a brawl", Unfollow: "Stop following", JoinParty: "Join the party",
  Barter: "Barter at a shop", Inventory: "Open inventory", MarkJobPlace: "Mark a job location",
  AddToConversation: "Invite someone to talk", ChangeAffection: "Change affection", CollectIngredients: "Gather ingredients",
  StandDown: "Stop fighting", CheckDirections: "Give directions", Listen: "Listen", PlanOuting: "Plan an outing",
};

/** Keep unfamiliar mod actions discoverable without changing their saved identifiers. */
export function actionName(id: string): string {
  return NAMES[id] ?? id.replace(/([a-z])([A-Z])/g, "$1 $2");
}

const GROUPS: Record<string, string[]> = {
  "Travel and followers": ["Follow", "LeadTo", "TravelTo", "CancelTravel", "Wait", "Unfollow", "MoveTo", "Teleport",
    "JoinParty", "FollowerOrder", "PartyOrder", "AgreePlan", "CheckDirections"],
  "Conversation and gestures": ["Emote", "Look", "Listen", "AddToConversation", "UseDialogueLine", "ShareConversation"],
  "Combat and magic": ["Brawl", "Attack", "CastSpell", "Flee", "StandDown"],
  "Trade and supplies": ["Trade", "Barter", "Inventory", "Service", "Loot", "OfferFood", "ShareFood", "CollectIngredients", "MarkJobPlace"],
  "Relationships": ["AcceptProposal", "ChangeAffection", "BreakEngagement", "Divorce", "ResolveMarriageCrisis", "LearnPlayerSpouses",
    "Affection", "PlanOuting", "WarmYou", "LowerStanding", "RaiseStanding"],
  "Crime and justice": ["ReportWitnessedCrime", "ReportCrime", "SettleCrime", "AbsolveCrime", "FineDisrespect"],
  "Intimacy": ["StopTouch", "ChildLeaves", "SexWithPlayer", "SexWithNPC", "GroupSexWithPlayer", "Redress", "Undress",
    "ChangePosition", "RateFavoritePositions", "ScenePace", "AddClimaxes", "BecomeAroused", "CoolDown", "RateAppetite"],
};

export function actionGroup(id: string): string {
  return Object.keys(GROUPS).find(group => GROUPS[group]!.includes(id)) ?? "Other actions";
}

// Add only the listed actions. Never enable combat or change intimate actions as a side effect.
export const ADDITIONS: Record<string, string[]> = {
  Social: ["Emote", "AddToConversation", "Listen", "ShareConversation"],
  Travelling: ["Follow", "Unfollow", "Wait", "TravelTo", "CancelTravel", "CollectIngredients"],
  Trading: ["Barter", "Trade", "Service"],
};
