Scriptname {MODULE}_Common Hidden
{Helpers every Mantella Living World module needs. Each module ships its own copy under its own name, because it works
without the others: edit only Shared/Scripts/Common.psc, the build writes the copies. Nothing here may name a script of
another mod beyond SKSE and PapyrusUtil: a script that names a missing one does not load, and the child check must.}

; Children are never offered, asked or rated anything intimate, and never asked along. Some mods clear the child flag, so
; the race is checked too.
bool Function IsMinor(Actor akActor) global
	If !akActor
		Return false
	ElseIf akActor.IsChild()
		Return true
	EndIf
	Race actorRace = akActor.GetRace()
	Return actorRace && StringUtil.Find(MiscUtil.GetRaceEditorID(actorRace), "Child") >= 0
EndFunction

; Upper-case hex of the low aiDigits digits, zero padded.
string Function Hex(int aiValue, int aiDigits) global
	string digits = "0123456789ABCDEF"
	string out = ""
	int i = 0
	While i < aiDigits
		out = StringUtil.GetNthChar(digits, Math.LogicalAnd(aiValue, 15)) + out
		aiValue = Math.RightShift(aiValue, 4)
		i += 1
	EndWhile
	Return out
EndFunction

; The base id Mantella uses for an NPC: the last six hex digits of the base form. GetActorBase, because a leveled NPC's
; leveled base is a temporary form shared by unrelated people.
string Function BaseId(Actor akNpc) global
	Return Hex(akNpc.GetActorBase().GetFormID(), 6)
EndFunction

; The NPC's file: named by the base id, unless the Integration Hub gave them one of their own for this talk (MLW_FileId:
; somebody else in it has that one).
string Function NpcFile(Actor akNpc) global
	Return "MantellaLivingWorld/npc/" + StorageUtil.GetStringValue(akNpc, "MLW_FileId", BaseId(akNpc)) + ".json"
EndFunction

; npc/<baseid>.json is shared by NPCs of different plugins whose base ids end in the same digits. The Integration Hub
; gives it to the one in the talk ("base_full"): true when that is another NPC than akNpc.
bool Function FileIsOthers(Actor akNpc, string asPath) global
	Return BaseFileIsOthers(akNpc.GetActorBase(), asPath)
EndFunction

bool Function BaseFileIsOthers(ActorBase akBase, string asPath) global
	string owner = JsonUtil.GetStringValue(asPath, "base_full")
	Return owner != "" && owner != Hex(akBase.GetFormID(), 8)
EndFunction

; A full plugin answers GetModByName, a light one GetLightModByName.
bool Function PluginLoaded(string asPlugin) global
	Return Game.GetModByName(asPlugin) != 255 || Game.GetLightModByName(asPlugin) != 65535
EndFunction

bool Function HubLoaded() global
	Return PluginLoaded("Mantella Living World - Integration Hub.esp")
EndFunction

; In the party: a teammate or hired (CurrentFollowerFaction rank 0 or more; dismissed is -1). A potential follower is not.
bool Function IsFollower(Actor akNpc) global
	If akNpc.IsPlayerTeammate()
		Return true
	EndIf
	Faction current = Game.GetFormFromFile(0x05C84E, "Skyrim.esm") as Faction
	Return current && akNpc.GetFactionRank(current) >= 0
EndFunction

; Sends one line to the running Mantella conversation as an in-game event.
Function AddEvent(string asLine) global
	int handle = ModEvent.Create("MantellaAddEvent")
	If handle
		ModEvent.PushString(handle, asLine)
		ModEvent.Send(handle)
	EndIf
EndFunction

; Tells Mantella that an action which requires a response has finished; the NPC answers after it.
Function ActionDone(string asIdentifier) global
	int handle = ModEvent.Create("Mantella_ActionResponseCompleted")
	If handle
		ModEvent.PushString(handle, asIdentifier)
		ModEvent.Send(handle)
	EndIf
EndFunction

; A short HUD line for what an action did, unless "Action notifications" is off in the Hub's MCM (MLW_ActionHud). No Hub,
; or an older one without it, counts as on.
Function Hud(string asText) global
	If asText == ""
		Return
	EndIf
	GlobalVariable on = None
	If HubLoaded()
		on = Game.GetFormFromFile(0x00080D, "Mantella Living World - Integration Hub.esp") as GlobalVariable
	EndIf
	If !on || on.GetValueInt() != 0
		Debug.Notification(asText)
	EndIf
EndFunction

; The Hub's speed testing: one row per stage in timing_game.csv while it is on (see MLW_Timing). asWho: the script.
Function TimingRow(string asWho, string asStage) global
	If StorageUtil.GetIntValue(None, "MLW_TimingOn", 0) == 1
		MiscUtil.WriteToFile("Data/SKSE/Plugins/StorageUtilData/MantellaLivingWorld/timing_game.csv", StorageUtil.GetIntValue(None, "MLW_TimingTalk", 0) + "," + Utility.GetCurrentRealTime() + "," + asWho + "," + asStage + ",\n", true, false)
	EndIf
EndFunction

; "A", "A and B", "A, B and C": adds one item. abLast: this is the last one.
string Function ListAdd(string asList, string asItem, bool abLast) global
	If asList == ""
		Return asItem
	ElseIf abLast
		Return asList + " and " + asItem
	EndIf
	Return asList + ", " + asItem
EndFunction

; The value after "<key>=" in a "k=v;k=v" summary; "" when it is not there.
string Function SummaryField(string asSummary, string asKey) global
	string text = ";" + asSummary + ";"
	string token = ";" + asKey + "="
	int at = StringUtil.Find(text, token)
	If at < 0
		Return ""
	EndIf
	int start = at + StringUtil.GetLength(token)
	Return StringUtil.Substring(text, start, StringUtil.Find(text, ";", start) - start)
EndFunction

; 1st, 2nd, 3rd, 4th ... 11th, 12th, 13th, 21st.
string Function Ordinal(int aiNumber) global
	int lastTwo = aiNumber % 100
	int last = aiNumber % 10
	If lastTwo >= 11 && lastTwo <= 13
		Return aiNumber + "th"
	ElseIf last == 1
		Return aiNumber + "st"
	ElseIf last == 2
		Return aiNumber + "nd"
	ElseIf last == 3
		Return aiNumber + "rd"
	EndIf
	Return aiNumber + "th"
EndFunction

; "1 day", "12 days".
string Function Days(int aiDays) global
	If aiDays == 1
		Return "1 day"
	EndIf
	Return aiDays + " days"
EndFunction
