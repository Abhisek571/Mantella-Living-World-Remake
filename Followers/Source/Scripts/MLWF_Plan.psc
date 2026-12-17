Scriptname MLWF_Plan extends Quest
{Mantella Living World - Followers: a plan agreed by talk before a fight (action AgreePlan). Each follower gets a part,
one of the orders that exist anyway. After the next fight against BIG_FIGHT enemies, or after PLAN_HOURS, their own orders
are back; one the player changed meanwhile stays as the player set it. The NPC's file keeps the plan ("battle_plan":
"start|end|text", game days) so World's battle account can say what was agreed.}

Actor Property PlayerRef Auto
MLWF_Main Property Main Auto

string Property ACTION_PLAN = "mantella_mlw_plan" AutoReadOnly
string Property KEY_PART = "MLWF_PlanPart" AutoReadOnly   ; on a follower; what they had before is kept beside it
string Property KEY_OLD = "MLWF_PlanOld" AutoReadOnly
string Property KEY_OLD_AGGRESSION = "MLWF_PlanOldAggression" AutoReadOnly
string Property KEY_OLD_ASSISTANCE = "MLWF_PlanOldAssistance" AutoReadOnly
string Property KEY_OLD_STYLE = "MLWF_PlanOldStyle" AutoReadOnly
string Property FACT_PLAN = "fact_mlwf_plan" AutoReadOnly
string Property FILE_PLAN = "battle_plan" AutoReadOnly
int Property BIG_FIGHT = 3 AutoReadOnly
float Property PLAN_HOURS = 12.0 AutoReadOnly
float Property LOOK_SECONDS = 6.0 AutoReadOnly
int Property NFF_DEFAULT_STYLE = 0 AutoReadOnly  ; SetCombatST's option that gives the follower's own style back
int Property NFF_SET_STYLE = 1 AutoReadOnly

float madeAt = 0.0
int mostEnemies = 0
Actor[] planned

Event OnInit()
	RegisterForModEvent("MantellaConversation_Advanced_Action_" + ACTION_PLAN, "OnPlan")
	RegisterForModEvent("MantellaConversation_Started", "OnConversationStarted")
EndEvent

; Registering again costs nothing and repairs a save where the registration was lost.
Event OnConversationStarted()
	RegisterForModEvent("MantellaConversation_Advanced_Action_" + ACTION_PLAN, "OnPlan")
EndEvent

Event OnPlan(Form akSpeaker, Form akConversation, int aiArguments)
	string plan = SKSE_HTTP.getString(aiArguments, "plan", "")
	string part = SKSE_HTTP.getString(aiArguments, "role", "")
	nwsFollowerControllerScript nff = Main.Controller()
	If !nff
		Main.Tell("", "Nothing happened: there is no follower framework to give the parts.")
		Return
	ElseIf PlayerRef.IsInCombat()
		Main.Tell("", "Nothing happened: the fight has already begun, it is too late for a plan.")
		Return
	EndIf
	Actor[] who = Main.ResolveSources(akSpeaker, akConversation, aiArguments)
	int i = 0
	While i < who.Length && who[i]
		TakePart(nff, who[i], part, plan)
		i += 1
	EndWhile
EndEvent

Function TakePart(nwsFollowerControllerScript akNff, Actor akActor, string asPart, string asPlan)
	string name = akActor.GetDisplayName()
	If !Main.InParty(akNff, akActor) || akActor.IsDead()
		Main.Tell("", name + " is not one of the player's followers and takes no part in the plan.")
		Return
	ElseIf !GivePart(akNff, akActor, asPart)
		Main.Tell("", "Nothing happened: the game was not told which part " + name + " takes.")
		Return
	EndIf
	If !planned
		planned = new Actor[10]
	EndIf
	If planned.Find(akActor) < 0
		int free = planned.Find(None)
		If free >= 0
			planned[free] = akActor
		EndIf
	EndIf
	madeAt = Utility.GetCurrentGameTime()
	mostEnemies = 0
	StorageUtil.SetStringValue(akActor, KEY_PART, asPart)
	string text = asPlan + " (" + name + ": " + PartName(asPart) + ")"
	int today = madeAt as int
	string path = MLWF_Common.NpcFile(akActor)
	If !MLWF_Common.FileIsOthers(akActor, path)
		JsonUtil.SetStringValue(path, FACT_PLAN, today + "|" + (today + 1) + "|3|The plan for the next fight, agreed with " + PlayerRef.GetDisplayName() + ": " + text)
		JsonUtil.SetStringValue(path, FILE_PLAN, madeAt + "|0|" + text)
		JsonUtil.Save(path)
	EndIf
	RegisterForSingleUpdate(LOOK_SECONDS)
EndFunction

string Function PartName(string asPart)
	If asPart == "stay_close"
		Return "stays close to the player"
	ElseIf asPart == "stay_out"
		Return "stays out of the fight"
	ElseIf asPart == "ranged"
		Return "shoots from afar"
	ElseIf asPart == "magic"
		Return "fights with magic"
	ElseIf asPart == "tank"
		Return "draws the enemies"
	ElseIf asPart == "healer"
		Return "heals"
	EndIf
	Return "fights hand to hand"
EndFunction

; The order behind a part. The first part of a plan keeps what the follower did before; a changed mind gives that back
; first, so only one thing of theirs is ever different. False: no such part.
bool Function GivePart(nwsFollowerControllerScript akNff, Actor akActor, string asPart)
	If asPart != "stay_close" && asPart != "stay_out" && asPart != "melee" && asPart != "ranged" && asPart != "magic" && asPart != "tank" && asPart != "healer"
		Return false
	EndIf
	GiveBack(akNff, akActor)
	StorageUtil.SetIntValue(akActor, KEY_OLD, Now(akNff, akActor, asPart))
	If asPart == "stay_close"
		Main.Order(Main.ORDER_DISTANCE, akActor, "near")
	ElseIf asPart == "stay_out"
		StorageUtil.SetIntValue(akActor, KEY_OLD_AGGRESSION, akActor.GetActorValue("Aggression") as int)
		StorageUtil.SetIntValue(akActor, KEY_OLD_ASSISTANCE, akActor.GetActorValue("Assistance") as int)
		Main.Order(Main.ORDER_PASSIVE, akActor)
	ElseIf asPart == "tank" || asPart == "healer"
		Main.Order(Main.ORDER_ROLE, akActor, asPart)
	Else
		followeraliasscript slot = akNff.SearchAlias(akActor, 1) as followeraliasscript
		If slot
			StorageUtil.SetFormValue(akActor, KEY_OLD_STYLE, slot.origCS)
		EndIf
		Main.Order(Main.ORDER_STYLE, akActor, asPart)
	EndIf
	Return true
EndFunction

; What the follower does now in the matter this part is about: a faction rank of NFF, or 1 for someone who fights.
int Function Now(nwsFollowerControllerScript akNff, Actor akActor, string asPart)
	If asPart == "stay_out"
		Return (akActor.GetActorValue("Assistance") > 0.0) as int
	ElseIf !akNff.varScript
		Return -1
	ElseIf asPart == "stay_close"
		Return akActor.GetFactionRank(akNff.varScript.nwsFF_NCRangeFac)
	ElseIf asPart == "tank" || asPart == "healer"
		Return akActor.GetFactionRank(akNff.varScript.nwsFF_RoleFac)
	EndIf
	Return akActor.GetFactionRank(akNff.varScript.nwsFF_CSFac)
EndFunction

; What Now() answers while the part is in force.
int Function During(string asPart)
	If asPart == "stay_close" || asPart == "healer"
		Return 1
	ElseIf asPart == "tank"
		Return 2
	ElseIf asPart == "ranged"
		Return 3
	ElseIf asPart == "magic"
		Return 6
	EndIf
	Return 0  ; stay_out, melee
EndFunction

Function GiveBack(nwsFollowerControllerScript akNff, Actor akActor)
	string part = StorageUtil.GetStringValue(akActor, KEY_PART)
	If part == ""
		Return
	EndIf
	int old = StorageUtil.GetIntValue(akActor, KEY_OLD)
	StorageUtil.UnsetStringValue(akActor, KEY_PART)
	StorageUtil.UnsetIntValue(akActor, KEY_OLD)
	int nowDoes = Now(akNff, akActor, part)
	int aggression = StorageUtil.GetIntValue(akActor, KEY_OLD_AGGRESSION, 1)
	int assistance = StorageUtil.GetIntValue(akActor, KEY_OLD_ASSISTANCE, 2)
	StorageUtil.UnsetIntValue(akActor, KEY_OLD_AGGRESSION)
	StorageUtil.UnsetIntValue(akActor, KEY_OLD_ASSISTANCE)
	If part == "stay_out" && nowDoes != old && nowDoes == During(part) && !Main.InParty(akNff, akActor)
		akActor.SetActorValue("Aggression", aggression)  ; sent away during the plan: NFF no longer looks after them
		akActor.SetActorValue("Assistance", assistance)
		Return
	EndIf
	If nowDoes == old || nowDoes != During(part) || !Main.InParty(akNff, akActor)
		Return  ; refused then, changed by the player since, or no longer a follower
	EndIf
	If part == "stay_out"
		Main.Behave(akNff, akActor, false, aggression, assistance)
	ElseIf part == "stay_close"
		Main.FollowDistance(akNff, akActor, RangeWord(old))
	ElseIf part == "tank" || part == "healer"
		If old < 0
			old = 0
		EndIf
		akNff.SetFollowerRole(akActor, old)
	Else
		ReferenceAlias slot = akNff.SearchAlias(akActor, 1)
		If old < 0
			akNff.SetCombatST(slot, akActor, NFF_DEFAULT_STYLE, 0)
		Else
			akNff.SetCombatST(slot, akActor, NFF_SET_STYLE, old)
			; NFF now takes the plan's style for the follower's own; put the real one back
			(slot as followeraliasscript).origCS = StorageUtil.GetFormValue(akActor, KEY_OLD_STYLE) as CombatStyle
		EndIf
		StorageUtil.UnsetFormValue(akActor, KEY_OLD_STYLE)
	EndIf
	Main.FactsFor(akNff, akActor)
EndFunction

string Function RangeWord(int aiRank)
	If aiRank == 1
		Return "near"
	ElseIf aiRank == 2
		Return "far"
	EndIf
	Return "normal"
EndFunction

Event OnUpdate()
	If !planned || !planned[0]
		Return
	ElseIf PlayerRef.IsInCombat()
		int enemies = Enemies()
		If enemies > mostEnemies
			mostEnemies = enemies
		EndIf
	ElseIf mostEnemies >= BIG_FIGHT || (Utility.GetCurrentGameTime() - madeAt) * 24.0 >= PLAN_HOURS
		EndPlan()
		Return
	EndIf
	RegisterForSingleUpdate(LOOK_SECONDS)
EndEvent

; Living enemies near the player now.
int Function Enemies()
	nwsFollowerControllerScript nff = Main.Controller()
	If !nff
		Return 0
	EndIf
	Actor[] members = Main.PartyMembers(nff)
	ObjectReference[] nearby = PO3_SKSEFunctions.FindAllReferencesOfFormType(PlayerRef, 62, Main.SCAN_RADIUS)
	int found = 0
	int i = 0
	While i < nearby.Length
		Actor other = nearby[i] as Actor
		If other && Main.IsEnemy(other, members)
			found += 1
		EndIf
		i += 1
	EndWhile
	Return found
EndFunction

; Every follower's own orders are back. Their files keep the plan with its end, for the account of the fight.
Function EndPlan()
	nwsFollowerControllerScript nff = Main.Controller()
	float over = Utility.GetCurrentGameTime()
	int i = 0
	While i < planned.Length
		Actor member = planned[i]
		planned[i] = None
		If member
			If nff
				GiveBack(nff, member)
			EndIf
			string path = MLWF_Common.NpcFile(member)
			string kept = JsonUtil.GetStringValue(path, FILE_PLAN)
			If kept != "" && !MLWF_Common.FileIsOthers(member, path)
				string[] parts = StringUtil.Split(kept, "|")
				JsonUtil.UnsetStringValue(path, FACT_PLAN)
				If parts.Length >= 3
					JsonUtil.SetStringValue(path, FILE_PLAN, parts[0] + "|" + over + "|" + parts[2])
				EndIf
				JsonUtil.Save(path)
			EndIf
		EndIf
		i += 1
	EndWhile
	mostEnemies = 0
EndFunction
