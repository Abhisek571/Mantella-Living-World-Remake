Scriptname MRB_Dates extends Quest
{Outings agreed in a talk: the action PlanOuting takes one to three people along, now or this evening, as friends or as
a date. After a Yes/No they walk with the player until somebody ends it, they part, a longer fight starts, someone dies
or twelve hours are over. Then everybody who was there remembers it as a moment (memory_add_moment_, read by the
Integration Hub), and whoever was not a follower goes back to their day. With a child along it is never a date.
Kept on its own quest so it works without M.A.R.A.S.}

Actor Property PlayerRef Auto

string Property ACTION_OUTING = "mantella_relationships_plan_outing" AutoReadOnly
string Property FACT = "fact_maras_outing" AutoReadOnly  ; fact_maras_ is this module's prefix in the Hub
string Property KEY_PLACES = "MRB_OutingPlaces" AutoReadOnly  ; on this quest: where they have been
int Property MOST = 3 AutoReadOnly
int Property MOST_PLACES = 5 AutoReadOnly
int Property NONE_PLANNED = 0 AutoReadOnly
int Property PLANNED = 1 AutoReadOnly
int Property OUT_NOW = 2 AutoReadOnly
float Property TICK = 5.0 AutoReadOnly
float Property HOUR = 0.0416667 AutoReadOnly  ; in game days
float Property EVENING = 0.75 AutoReadOnly  ; 18:00
float Property LONGEST_HOURS = 12.0 AutoReadOnly
float Property SHORTEST_HOURS = 0.5 AutoReadOnly  ; less is no outing to remember
float Property MEETING_RANGE = 4000.0 AutoReadOnly
float Property FIGHT_SECONDS = 60.0 AutoReadOnly
float Property PARTED_SECONDS = 60.0 AutoReadOnly
int Property PRIORITY = 80 AutoReadOnly
int Property MOST_HOME_TRIES = 12 AutoReadOnly  ; a minute
string Property DEATH = "someone died" AutoReadOnly

Actor[] members
int phase = 0
string place = ""
bool romantic = false
float startsAt = 0.0
float lastTick = 0.0
float fightFor = 0.0
float awayFor = 0.0
bool travelled = false   ; time jumped during the outing: a fast travel or a carriage, so they may be far from home
Actor[] homeward         ; people still to be put back home after that
int homeTries = 0

Event OnInit()
	RegisterForModEvent("MantellaConversation_Advanced_Action_" + ACTION_OUTING, "OnPlan")
EndEvent

Event OnPlan(Form akSpeaker, Form akConversation, int aiArguments)
	string when = SKSE_HTTP.getString(aiArguments, "when", "now")
	If when == "end"
		EndOuting("they said goodbye")
	Else
		Plan(People(akSpeaker as Actor, akConversation as MantellaConversation, SKSE_HTTP.getStringArray(aiArguments, "source")), SKSE_HTTP.getString(aiArguments, "place", ""), when, SKSE_HTTP.getString(aiArguments, "kind", "friends") == "date")
	EndIf
	MRB_Common.ActionDone(ACTION_OUTING)
EndEvent

; Who said yes: the named people of this talk, else the speaker.
Actor[] Function People(Actor akSpeaker, MantellaConversation akTalk, string[] asNames)
	Actor[] found = new Actor[3]
	int n = 0
	int i = 0
	While akTalk && i < asNames.Length && n < MOST
		Actor npc = akTalk.GetActorByName(asNames[i])
		If npc && npc != PlayerRef && found.Find(npc) < 0
			found[n] = npc
			n += 1
		EndIf
		i += 1
	EndWhile
	If n == 0
		found[0] = akSpeaker
	EndIf
	Return found
EndFunction

Function Plan(Actor[] akPeople, string asPlace, string asWhen, bool abDate)
	string player = PlayerRef.GetDisplayName()
	If phase == OUT_NOW
		MRB_Common.AddEvent(player + " is already out with " + Names(None) + "; that ends first.")
		Return
	EndIf
	bool child = false
	int i = 0
	While i < akPeople.Length
		If akPeople[i] && akPeople[i].IsDead()
			akPeople[i] = None
		EndIf
		child = child || (akPeople[i] && MRB_Common.IsMinor(akPeople[i]))
		i += 1
	EndWhile
	Actor[] before = members
	members = akPeople
	string who = Names(None)
	If who == ""
		members = before
		Return
	EndIf
	bool asDate = abDate && !child
	bool tonight = asWhen == "evening" && DayPart() < EVENING
	string words = "Outing"
	If asDate
		words = "Date"
	EndIf
	string question = words + " with " + who
	If asPlace != ""
		question += " to " + asPlace
	EndIf
	If tonight
		question += " this evening"
	EndIf
	If SkyMessage.Show(question + "?", "Yes", "No") != "Yes"
		members = before
		MRB_Common.AddEvent(player + " chose not to go: no outing was planned.")
		Return
	EndIf
	place = asPlace
	romantic = asDate
	lastTick = Utility.GetCurrentGameTime()
	If tonight
		phase = PLANNED
		startsAt = Math.Floor(lastTick) + EVENING
		MRB_Common.AddEvent("It is agreed: " + player + " and " + who + " go out this evening" + ToPlace() + ". They meet after six, where " + who + " is then.")
		MRB_Common.Hud("This evening: " + words + " with " + who)
	Else
		Begin()
	EndIf
	RegisterForSingleUpdate(TICK)
EndFunction

Function Begin()
	phase = OUT_NOW
	startsAt = Utility.GetCurrentGameTime()
	fightFor = 0.0
	awayFor = 0.0
	travelled = false
	StorageUtil.StringListClear(self, KEY_PLACES)
	NotePlace()
	int i = 0
	While i < members.Length
		If members[i]
			WriteFact(members[i], OutText(members[i]))
		EndIf
		i += 1
	EndWhile
	WalkAlong(true)
	MRB_Common.AddEvent(Names(None) + " and " + PlayerRef.GetDisplayName() + " set out together now" + ToPlace() + KindText() + ".")
	MRB_Common.Hud("Out with " + Names(None))
EndFunction

; They follow the player; followers do anyway. Asked again at every look, because another mod can take it away
; and they stop after a few steps.
Function WalkAlong(bool abStart)
	Package walk = FollowPackage()
	int i = 0
	While i < members.Length
		Actor npc = members[i]
		If npc && !npc.IsPlayerTeammate() && (abStart || ActorUtil.CountPackageOverride(npc) == 0)
			ActorUtil.AddPackageOverride(npc, walk, PRIORITY, 1)
			npc.EvaluatePackage()
		EndIf
		i += 1
	EndWhile
EndFunction

Event OnUpdate()
	SendHome(false)
	If phase == NONE_PLANNED
		If homeward
			RegisterForSingleUpdate(TICK)
		EndIf
		Return
	EndIf
	float now = Utility.GetCurrentGameTime()
	If phase == PLANNED
		WaitForEvening(now)
	Else
		Watch(now)
	EndIf
	lastTick = now
	If phase != NONE_PLANNED || homeward
		RegisterForSingleUpdate(TICK)
	EndIf
EndEvent

Function WaitForEvening(float afNow)
	If afNow >= Math.Floor(startsAt) + 1.0
		Remember("The evening out" + ToPlace() + " that " + PlayerRef.GetDisplayName() + " and I had planned never happened: " + PlayerRef.GetDisplayName() + " did not come.", "memory_add_rel_", "0.6")
		phase = NONE_PLANNED
	ElseIf afNow >= startsAt && !PlayerRef.IsInCombat() && EverybodyNear()
		Begin()
	EndIf
EndFunction

Function Watch(float afNow)
	If SomebodyDied()
		EndOuting(DEATH)
		Return
	ElseIf (afNow - startsAt) / HOUR >= LONGEST_HOURS
		EndOuting("the day was over")
		Return
	EndIf
	WalkAlong(false)
	If PlayerRef.IsInCombat()
		fightFor += TICK
	Else
		fightFor = 0.0
	EndIf
	If fightFor >= FIGHT_SECONDS
		EndOuting("a fight broke out")
		Return
	EndIf
	bool jumped = (afNow - lastTick) / HOUR > SHORTEST_HOURS
	travelled = travelled || jumped  ; also when they are near: the game takes people on a follow package along by itself
	If EverybodyNear()
		awayFor = 0.0
		NotePlace()
	ElseIf jumped
		BringAlong()
	Else
		awayFor += TICK
		If awayFor >= PARTED_SECONDS
			EndOuting("they went separate ways")
		EndIf
	EndIf
EndFunction

; asWhy: how it ended, for their memory.
Function EndOuting(string asWhy)
	If phase == PLANNED
		phase = NONE_PLANNED
		MRB_Common.AddEvent("The evening out is called off.")
		Return
	ElseIf phase != OUT_NOW
		Return
	EndIf
	phase = NONE_PLANNED
	string kind = "memory_add_moment_"
	If asWhy == DEATH
		kind = "memory_add_rel_"  ; remembered, never brought up as a fond moment
	EndIf
	Package walk = FollowPackage()
	float hours = (Utility.GetCurrentGameTime() - startsAt) / HOUR
	int i = 0
	While i < members.Length
		Actor npc = members[i]
		If npc
			ActorUtil.RemovePackageOverride(npc, walk)
			npc.EvaluatePackage()
			WriteFact(npc, "")
			If hours >= SHORTEST_HOURS && !npc.IsDead()
				RememberFor(npc, OutingText(npc, hours, asWhy), kind, "0.9")
			EndIf
		EndIf
		i += 1
	EndWhile
	If travelled
		SendHome(true)
		homeward = members
		homeTries = 0
		travelled = false
		RegisterForSingleUpdate(TICK)
	EndIf
	MRB_Common.AddEvent("The outing with " + Names(None) + " is over: " + asWhy + ".")
	MRB_Common.Hud("The outing with " + Names(None) + " is over")
	StorageUtil.StringListClear(self, KEY_PLACES)
EndFunction

string Function OutingText(Actor akNpc, float afHours, string asWhy)
	string text = PlayerRef.GetDisplayName() + " and I went out together"
	string others = Names(akNpc)
	If others != ""
		text += ", with " + others
	EndIf
	text += KindText()
	int n = StorageUtil.StringListCount(self, KEY_PLACES)
	int i = 0
	While i < n
		If i == 0
			text += ": "
		ElseIf i == n - 1
			text += " and "
		Else
			text += ", "
		EndIf
		text += StorageUtil.StringListGet(self, KEY_PLACES, i)
		i += 1
	EndWhile
	int hours = (afHours + 0.5) as int
	If hours <= 1
		text += ", for about an hour"
	Else
		text += ", for about " + hours + " hours"
	EndIf
	Return text + "; it ended when " + asWhy + "."
EndFunction

string Function OutText(Actor akNpc)
	int today = Utility.GetCurrentGameTime() as int
	string text = "is out with " + PlayerRef.GetDisplayName() + " right now" + KindText() + ToPlace()
	string others = Names(akNpc)
	If others != ""
		text += ", together with " + others
	EndIf
	Return today + "|" + (today + 1) + "|3|" + akNpc.GetDisplayName() + " " + text
EndFunction

string Function KindText()
	If romantic
		Return ", as a date"
	EndIf
	Return ""
EndFunction

string Function ToPlace()
	If place == ""
		Return ""
	EndIf
	Return " to " + place
EndFunction

; The names of who is along, without akSkip.
string Function Names(Actor akSkip)
	string[] found = new string[3]
	int n = 0
	int i = 0
	While members && i < members.Length
		If members[i] && members[i] != akSkip
			found[n] = members[i].GetDisplayName()
			n += 1
		EndIf
		i += 1
	EndWhile
	string list = ""
	i = 0
	While i < n
		list = MRB_Common.ListAdd(list, found[i], i == n - 1)
		i += 1
	EndWhile
	Return list
EndFunction

bool Function EverybodyNear()
	int i = 0
	While i < members.Length
		If members[i] && (!members[i].Is3DLoaded() || members[i].GetDistance(PlayerRef) > MEETING_RANGE)
			Return false
		EndIf
		i += 1
	EndWhile
	Return true
EndFunction

bool Function SomebodyDied()
	int i = 0
	While i < members.Length
		If members[i] && members[i].IsDead()
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

; People who fast travelled along are far from home: put back there as soon as nobody sees it (abNow: at once).
Function SendHome(bool abNow)
	If !homeward
		Return
	EndIf
	bool waiting = false
	bool moved = false
	int i = 0
	While i < homeward.Length
		Actor npc = homeward[i]
		If npc
			If npc.IsDead() || npc.IsPlayerTeammate() || (phase == OUT_NOW && members.Find(npc) >= 0)
				homeward[i] = None
			ElseIf abNow
				npc.MoveToMyEditorLocation()
				homeward[i] = None
			ElseIf !npc.Is3DLoaded()
				; a move while the game is just unloading them can be lost: looked at again until they are there
				If homeTries >= MOST_HOME_TRIES || (homeTries > 0 && npc.GetCurrentLocation() == npc.GetEditorLocation())
					homeward[i] = None
				Else
					npc.MoveToMyEditorLocation()
					moved = true
					waiting = true
				EndIf
			Else
				waiting = true
			EndIf
		EndIf
		i += 1
	EndWhile
	If moved
		homeTries += 1
	EndIf
	If !waiting
		homeward = None
	EndIf
EndFunction

Function BringAlong()
	int i = 0
	While i < members.Length
		If members[i] && !members[i].Is3DLoaded()
			members[i].MoveTo(PlayerRef, -120.0 * (i + 1), 80.0, 0.0)
			members[i].EvaluatePackage()
		EndIf
		i += 1
	EndWhile
	awayFor = 0.0
EndFunction

; Where they are now, once each, at most five.
Function NotePlace()
	Location here = PlayerRef.GetCurrentLocation()
	If here && here.GetName() != "" && StorageUtil.StringListCount(self, KEY_PLACES) < MOST_PLACES
		StorageUtil.StringListAdd(self, KEY_PLACES, here.GetName(), false)
	EndIf
EndFunction

Function Remember(string asText, string asKey, string asImportance)
	int i = 0
	While i < members.Length
		If members[i] && !members[i].IsDead()
			RememberFor(members[i], asText, asKey, asImportance)
		EndIf
		i += 1
	EndWhile
EndFunction

; The Hub's memory_inbox turns this into one memory at their next talk.
Function RememberFor(Actor akNpc, string asText, string asKey, string asImportance)
	string path = MRB_Common.NpcFile(akNpc)
	If MRB_Common.FileIsOthers(akNpc, path)
		Return
	EndIf
	int day = Utility.GetCurrentGameTime() as int
	JsonUtil.SetStringValue(path, asKey + "outing" + (Math.Floor(startsAt * 24.0)), day + "|" + asImportance + "|" + asText)
	JsonUtil.Save(path)
EndFunction

Function WriteFact(Actor akNpc, string asFact)
	string path = MRB_Common.NpcFile(akNpc)
	If MRB_Common.FileIsOthers(akNpc, path)
		Return
	EndIf
	If asFact == ""
		JsonUtil.UnsetStringValue(path, FACT)
	Else
		JsonUtil.SetStringValue(path, FACT, asFact)
	EndIf
	JsonUtil.Save(path)
EndFunction

; DefaultFollowPlayer of the base game: no conditions, no quest. (FollowPlayer, 0750BE, is only the template it is built
; from: an NPC given that one stands still.)
Package Function FollowPackage()
	Return Game.GetFormFromFile(0x04B037, "Skyrim.esm") as Package
EndFunction

float Function DayPart()
	float now = Utility.GetCurrentGameTime()
	Return now - Math.Floor(now)
EndFunction
