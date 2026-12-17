Scriptname MLWQ_Main extends Quest
{Mantella Living World - Quests: the dialogue lines an NPC could say to the player right now, offered to Mantella, and
the UseDialogueLine action that carries one out.
  When an NPC joins a talk, the plugin lists their lines into quest_lines.json (read by Mantella's side for the prompt)
  and "mlwq_lines" in their npc file opens the action for them (the Hub's gate mlwq_lines=1).
  UseDialogueLine: the line is named by its number in that list. One line per NPC per reply, never children, quest
  lines ask the player Yes or No first (MCM), service lines only when allowed (MCM). After a line the list is made again,
  since a quest stage may have moved for anyone in the talk.}

Actor Property PlayerRef Auto
GlobalVariable Property MLWQ_On Auto            ; the module on or off
GlobalVariable Property MLWQ_AskQuestLines Auto ; ask the player before a quest line is used
GlobalVariable Property MLWQ_AllowService Auto  ; trade and goodbye lines too (read by the plugin)
GlobalVariable Property MLWQ_AllowWork Auto  ; rooms, training and carriages, always after Yes or No (read by the plugin)
GlobalVariable Property MLWQ_PrivateGuild Auto   ; guild secret lines held back near outsiders (read by the plugin)
GlobalVariable Property MLWQ_GreetingFollowUp Auto  ; the quest greeting the game would open with (read by the plugin)
GlobalVariable Property MLWQ_JournalFacts Auto  ; journal facts: objectives that point at an NPC, followers' plan (read by the plugin)
GlobalVariable Property MLWQ_FollowerObjective Auto  ; followers know the shown objective of tracked quests (read by the plugin)

string Property ACTION_USE = "mantella_mlwq_use_dialogue_line" AutoReadOnly
string Property ADVANCED = "MantellaConversation_Advanced_Action_" AutoReadOnly
string Property LEGACY = "MantellaConversation_Action_" AutoReadOnly
float Property ONE_PER_REPLY = 8.0 AutoReadOnly  ; real seconds in which a second line from the same NPC is refused
float Property AFTER_LINE = 3.0 AutoReadOnly     ; real seconds for a fired line's fragments to run (the end one runs at 1)
float Property DECLINE_DAYS = 1.0 AutoReadOnly  ; game days a line the player said No to is marked as declined
string Property DECLINED_INFO = "MLWQ_DeclinedInfo" AutoReadOnly  ; on the NPC: infos the player said No to
string Property DECLINED_DAY = "MLWQ_DeclinedDay" AutoReadOnly    ; on the NPC: the game day of each No (same order)
string Property PENDING = "MLWQ_PendingRefresh" AutoReadOnly  ; NPCs who used a line and wait for a fresh list
; Ends the event that tells Mantella's side to look at an NPC's lines again (lw_quests/quests.py MARKER_SUFFIX).
string Property LINES_CHANGED = "'s dialogue lines may have changed." AutoReadOnly

Event OnInit()
	Register()
EndEvent

; Safe to call any number of times (OnInit and every game load).
Function Register()
	RegisterForModEvent("MantellaConversation_NPC_Added", "OnNpcAdded")
	RegisterForModEvent(ADVANCED + ACTION_USE, "OnUseAdvanced")
	RegisterForModEvent(LEGACY + ACTION_USE, "OnUseLegacy")
	RegisterForModEvent("MLW_ReportRequest", "OnReportRequest")
EndFunction

Event OnNpcAdded(Form akActor)
	Actor npc = akActor as Actor
	If npc && npc != PlayerRef
		If !npc.GetActorBase().IsUnique()
			Utility.Wait(0.5)  ; two guards of one kind in a talk: the Integration Hub first says whose file is whose
		EndIf
		Refresh(npc)
	EndIf
EndEvent

; Lists the NPC's lines for Mantella's side and opens or closes the action for them.
int Function Refresh(Actor akNpc)
	int count = 0
	int facts = 0
	If MLWQ_On.GetValueInt() == 1 && !akNpc.IsDead() && !MLWQ_Common.IsMinor(akNpc)
		count = MLWQ_Native.RefreshLines(akNpc)
		facts = MLWQ_Native.FactCount(akNpc)
	EndIf
	string path = MLWQ_Common.NpcFile(akNpc)
	If MLWQ_Common.FileIsOthers(akNpc, path)
		Return count  ; their own join writes it
	EndIf
	bool hadAny = JsonUtil.GetIntValue(path, "mlwq_lines", 0) == 1 || JsonUtil.GetIntValue(path, "mlwq_facts", 0) == 1
	JsonUtil.SetIntValue(path, "mlwq_lines", (count > 0) as int)
	JsonUtil.SetIntValue(path, "mlwq_facts", (facts > 0) as int)
	JsonUtil.SetIntValue(path, "mlwq_off", (MLWQ_On.GetValueInt() != 1) as int)  ; off: the plugin's older list is not used
	JsonUtil.SetStringValue(path, "mlwq_declined", DeclinedList(akNpc))
	JsonUtil.Save(path)
	int handle = ModEvent.Create("MLW_RefreshNpc")
	If handle
		ModEvent.PushForm(handle, akNpc)
		ModEvent.Send(handle)
	EndIf
	If count > 0 || facts > 0 || hadAny
		MLWQ_Common.AddEvent(akNpc.GetDisplayName() + LINES_CHANGED)  ; Mantella's side puts the new list in the talk once, if it changed
	EndIf
	Return count
EndFunction

Event OnUseAdvanced(Form akSpeaker, Form akConversation, int aiArguments)
	Actor npc = akSpeaker as Actor
	Send(UseLine(npc, SKSE_HTTP.getString(aiArguments, "line", "")))
	MLWQ_Common.ActionDone(ACTION_USE)
	RefreshLater(npc)
EndEvent

; Mantella sent no arguments: no line was named.
Event OnUseLegacy(Form akSpeaker)
	Actor npc = akSpeaker as Actor
	string name = "Nobody"
	If npc
		name = npc.GetDisplayName()
	EndIf
	Send(name + " named no dialogue line, so none was used.")
	MLWQ_Common.ActionDone(ACTION_USE)
EndEvent

; Returns the event line for the talk.
string Function UseLine(Actor akNpc, string asWhich)
	If !akNpc || akNpc == PlayerRef || akNpc.IsDead()
		Return "Nobody could use a dialogue line just now."
	EndIf
	string name = akNpc.GetDisplayName()
	If MLWQ_On.GetValueInt() != 1
		Return name + " used no dialogue line: Living World Quests is switched off."
	EndIf
	If MLWQ_Common.IsMinor(akNpc)
		Return name + " used no dialogue line."
	EndIf
	float now = Utility.GetCurrentRealTime()
	float since = now - StorageUtil.GetFloatValue(akNpc, "MLWQ_FiredAt", -1000.0)
	If since >= 0.0 && since < ONE_PER_REPLY
		Return name + " already used a dialogue line in this reply; only one counts."
	EndIf
	StorageUtil.SetFloatValue(akNpc, "MLWQ_FiredAt", now)  ; claimed before the Yes/No box, so a second action waits out
	int number = LineNumber(asWhich)
	int info = MLWQ_Native.ListedLine(akNpc, number)
	If !info
		MLWQ_Native.GetAvailableLines(akNpc)  ; the list may be older than this talk: make it again and look once more
		info = MLWQ_Native.ListedLine(akNpc, number)
	EndIf
	If !info
		StorageUtil.UnsetFloatValue(akNpc, "MLWQ_FiredAt")  ; nothing was used: the right number may still come in this reply
		Return name + " has no dialogue line " + asWhich + " now, so none was used."
	EndIf
	string prompt = MLWQ_Native.LinePrompt(info)
	If MLWQ_Native.IsQuestLine(info) && MLWQ_AskQuestLines.GetValueInt() == 1
		string pick = SkyMessage.Show(name + " is about to answer the dialogue line:\n\"" + prompt + "\"\n\nThis can move a quest on. Let it happen?", "Yes", "No")
		If pick != "Yes"
			RememberDeclined(akNpc, info)
			Return PlayerName() + " did not want " + name + " to go on with \"" + prompt + "\" yet; nothing in the quest changed."
		EndIf
	EndIf
	string work = MLWQ_Native.LineWork(info)
	If work != "" && SkyMessage.Show(name + ": \"" + prompt + "\"\n\n" + WorkText(work), "Yes", "No") != "Yes"
		Return PlayerName() + " said no to \"" + prompt + "\" after all; nothing was paid."
	ElseIf work == "carriage"
		akNpc.Activate(PlayerRef)  ; the driver's own menu: which town, at the game's price
		Return name + " asks " + PlayerName() + " where to go."
	EndIf
	If !MLWQ_Native.FireLine(akNpc, info)
		Return "The dialogue line \"" + prompt + "\" was not open to " + name + " any more, so nothing changed."
	EndIf
	Log("fired " + info + " \"" + prompt + "\" for " + name)
	Return name + " went through the dialogue line \"" + prompt + "\" with " + PlayerName() + "; the game carried it out."
EndFunction

string Function WorkText(string asWork)
	If asWork == "training"
		Return "This opens the training menu. Train now?"
	ElseIf asWork == "carriage"
		Return "This opens the driver's menu, where you pick the town. Go on?"
	EndIf
	Return "Rent the room for that price?"
EndFunction

; The player said No to this line: Mantella's side marks it for a day, so the NPC does not offer it again at once.
Function RememberDeclined(Actor akNpc, int aiInfo)
	ForgetDeclined(akNpc, StorageUtil.IntListFind(akNpc, DECLINED_INFO, aiInfo))  ; a fresh No replaces an older one
	StorageUtil.IntListAdd(akNpc, DECLINED_INFO, aiInfo)
	StorageUtil.FloatListAdd(akNpc, DECLINED_DAY, Utility.GetCurrentGameTime())
EndFunction

; Removes entry aiIndex from both lists (nothing for -1).
Function ForgetDeclined(Actor akNpc, int aiIndex)
	If aiIndex < 0
		Return
	EndIf
	StorageUtil.IntListRemoveAt(akNpc, DECLINED_INFO, aiIndex)
	StorageUtil.FloatListRemoveAt(akNpc, DECLINED_DAY, aiIndex)
EndFunction

; The infos the player said No to within DECLINE_DAYS, as 8-digit hex ids joined by commas ("" for none). Older ones
; are dropped on the way.
string Function DeclinedList(Actor akNpc)
	float oldest = Utility.GetCurrentGameTime() - DECLINE_DAYS
	string out = ""
	int i = StorageUtil.IntListCount(akNpc, DECLINED_INFO)
	While i > 0
		i -= 1
		If StorageUtil.FloatListGet(akNpc, DECLINED_DAY, i) < oldest
			ForgetDeclined(akNpc, i)
		Else
			If out != ""
				out = "," + out
			EndIf
			out = MLWQ_Common.Hex(StorageUtil.IntListGet(akNpc, DECLINED_INFO, i), 8) + out
		EndIf
	EndWhile
	Return out
EndFunction

; "3", "#3", "L3", "line 3" -> 3; anything else -> 0.
int Function LineNumber(string asWhich)
	string digits = ""
	int i = 0
	int len = StringUtil.GetLength(asWhich)
	While i < len
		string c = StringUtil.GetNthChar(asWhich, i)
		If StringUtil.IsDigit(c)
			digits += c
		ElseIf digits != ""
			i = len  ; the first run of digits only
		EndIf
		i += 1
	EndWhile
	If digits == ""
		Return 0
	EndIf
	Return digits as int
EndFunction

; A fired line may move a quest on, for anyone in the talk: once its fragments have run, tell what changed hands and
; list again the lines of everyone in the talk and of every NPC who used a line. A second line within the wait only
; adds to the queue.
Function RefreshLater(Actor akNpc)
	If akNpc
		StorageUtil.FormListAdd(self, PENDING, akNpc, false)
		RegisterForSingleUpdate(AFTER_LINE)
	EndIf
EndFunction

Event OnUpdate()
	SendOutcome()
	RefreshTalk()
	int i = StorageUtil.FormListCount(self, PENDING)
	While i > 0
		i -= 1
		Actor npc = StorageUtil.FormListGet(self, PENDING, i) as Actor
		If npc  ; one who left the talk before the wait was over
			Refresh(npc)
		EndIf
	EndWhile
	StorageUtil.FormListClear(self, PENDING)
EndEvent

; What the fired line really handed over or took, so the NPC names the real reward. Nothing when nothing moved.
Function SendOutcome()
	string[] moved = MLWQ_Native.TakeOutcome()
	If moved.Length < 2 || (moved[0] == "" && moved[1] == "")
		Return
	EndIf
	string text = "With the dialogue line just used, " + PlayerName()
	If moved[0] != ""
		text += " received " + moved[0]
	EndIf
	If moved[0] != "" && moved[1] != ""
		text += " and"
	EndIf
	If moved[1] != ""
		text += " handed over " + moved[1]
	EndIf
	Send(text + ".")
EndFunction

; Everyone in Mantella's talk but the player; each is taken off the queue so nobody is listed twice.
Function RefreshTalk()
	MantellaConversation talk = Game.GetFormFromFile(0x03D41A, "Mantella.esp") as MantellaConversation
	If !talk || !talk.IsRunning()
		Return
	EndIf
	int i = talk.CountActorsInConversation()
	While i > 0
		i -= 1
		Actor npc = talk.GetActorInConversationByIndex(i)
		If npc && npc != PlayerRef
			StorageUtil.FormListRemove(self, PENDING, npc, true)
			Refresh(npc)
		EndIf
	EndWhile
EndFunction

; ---------------------------------------------------------------------------
; Helpers
; ---------------------------------------------------------------------------

string Function PlayerName()
	Return PlayerRef.GetDisplayName()
EndFunction

Function Log(string asText)
	MLWQ_HubLink.Log("quests", asText)
EndFunction

; One event line for the running Mantella conversation.
Function Send(string asLine)
	MLWQ_Common.AddEvent(asLine)
	Log(asLine)
EndFunction

Event OnReportRequest()
	If !MLWQ_Common.HubLoaded()
		Return
	EndIf
	MLW_Hub hub = MLWQ_HubLink.Hub()
	If hub
		hub.ReportAdd("quests", "on " + MLWQ_On.GetValueInt() + ", ask before quest lines " + MLWQ_AskQuestLines.GetValueInt() + ", service lines " + MLWQ_AllowService.GetValueInt() + ", rooms, training and carriages " + MLWQ_AllowWork.GetValueInt() + ", journal facts " + MLWQ_JournalFacts.GetValueInt() + ", follower objective " + MLWQ_FollowerObjective.GetValueInt() + ", private guild talk " + MLWQ_PrivateGuild.GetValueInt() + ", quest greetings " + MLWQ_GreetingFollowUp.GetValueInt())
	EndIf
EndEvent
