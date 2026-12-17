Scriptname MLW_TalkBox extends Quest
{The talk box: one key (MCM, no key by default) during a Mantella conversation. A tap opens a box with what can be done
in this talk right now, holding it for HOLD_SECONDS interrupts the NPC. What needs Mantella's side is written to
SKSE/Plugins/StorageUtilData/MantellaLivingWorld/talk_control.json, which Mantella - Direct AI Connect reads
(talk_control.py); it says in talk_box.json at each talk start that it does, and whether NPCs get pictures. The commands
in the second box are the hotkeys' own (MLW_Command, MLW_Release, MLW_Setup, MLW_Console).

During a talk with the player it also watches once a second: a fight that breaks out cuts the reply short (switch
fight_cuts_in), walking away ends the talk with a goodbye (walk_away_ends), and what the player aims at goes to
pointing.json, so the NPC knows what "this" is.}

Actor Property PlayerRef Auto

string Property HUB_PLUGIN = "Mantella Living World - Integration Hub.esp" AutoReadOnly
string Property PICKS = "MantellaLivingWorld/talk_control.json" AutoReadOnly
string Property SERVER_SIDE = "MantellaLivingWorld/talk_box.json" AutoReadOnly
string Property SWITCHES = "MantellaLivingWorld/annoyances.json" AutoReadOnly
string Property POINTING = "MantellaLivingWorld/pointing.json" AutoReadOnly
string Property NEAR = "MantellaLivingWorld/shout_near.json" AutoReadOnly
string Property HERE = "MantellaLivingWorld/here.json" AutoReadOnly
string Property COMING = "MantellaLivingWorld/shout_join.json" AutoReadOnly

float Property HOLD_SECONDS = 0.4 AutoReadOnly
int Property MAX_PICKS = 20 AutoReadOnly
float Property WHISPER_UNITS = 142.0 AutoReadOnly      ; 2 m, earshot.py's WHISPER_RANGE_M
float Property SHOUT_JOIN_UNITS = 1065.0 AutoReadOnly  ; 15 m
int Property MAX_JOIN = 2 AutoReadOnly
float Property LEFT_UNITS = 852.0 AutoReadOnly         ; 12 m
float Property GONE_UNITS = 4261.0 AutoReadOnly        ; 60 m: fast travel or a ride, too far for a goodbye
int Property LEFT_TICKS = 4 AutoReadOnly
float Property WALKED_UNITS = 70.0 AutoReadOnly        ; 1 m: less is standing still
float Property FIGHT_PAUSE_SECONDS = 30.0 AutoReadOnly

int registeredKey = 0
bool boxOpen = false
bool watching = false
bool ready = false       ; this Mantella reads the picks
bool vision = false      ; NPCs get pictures
string voicePick = ""    ; whisper or shout, for the player's next line
bool lineDue = false     ; Mantella has waited for the player since voicePick was set
bool fighting = false
float lastFight = -1000.0
int leftTicks = 0
float leftFrom = 0.0     ; distance when the player started to walk away...
float leftX = 0.0        ; ...and where the player was then
float leftY = 0.0
float shoutUntil = 0.0
ObjectReference aimed = None
ObjectReference written = None

Event OnInit()
	Register()
EndEvent

Function Register()
	RegisterForModEvent("MantellaConversation_Started", "OnTalkStarted")
	RegisterForModEvent("MantellaConversation_Ended", "OnTalkEnded")
	SyncKey()
EndFunction

GlobalVariable Function HubGlobal(int aiForm)
	Return Game.GetFormFromFile(aiForm, HUB_PLUGIN) as GlobalVariable
EndFunction

; Called by MLW_Setup.Sync (after a loading screen and when the MCM closes). A key one of the Hub's other hotkeys
; already uses is left to that one.
Function SyncKey()
	int wanted = KeyOf(0x00081B)
	If wanted == KeyOf(0x000805) || wanted == KeyOf(0x00080C) || wanted == KeyOf(0x00080F)
		wanted = 0
	EndIf
	If wanted != registeredKey
		If registeredKey > 0
			UnregisterForKey(registeredKey)
		EndIf
		If wanted > 0
			RegisterForKey(wanted)
		EndIf
		registeredKey = wanted
	EndIf
	If !watching && Talk()  ; a save loaded in the middle of a talk
		StartWatching()
	EndIf
EndFunction

int Function KeyOf(int aiForm)
	GlobalVariable setting = HubGlobal(aiForm)
	If setting
		Return setting.GetValueInt()
	EndIf
	Return 0
EndFunction

; The running talk the player is in, else None.
MantellaConversation Function Talk()
	MantellaConversation c = Game.GetFormFromFile(0x03D41A, "Mantella.esp") as MantellaConversation
	If c && c.IsRunning() && c.IsPlayerInConversation()
		Return c
	EndIf
	Return None
EndFunction

MLW_Channel Function Channel()
	Return Game.GetFormFromFile(0x000823, HUB_PLUGIN) as MLW_Channel
EndFunction

; ---------------------------------------------------------------------------
; The key and the box
; ---------------------------------------------------------------------------

Event OnKeyUp(int aiKeyCode, float afHoldTime)
	If aiKeyCode != registeredKey || boxOpen || Utility.IsInMenuMode() || UI.IsTextInputEnabled()
		Return
	EndIf
	MantellaConversation c = Talk()
	If !c
		Return
	EndIf
	If afHoldTime >= HOLD_SECONDS
		Interrupt()
		Return
	EndIf
	Open()
EndEvent

Function Interrupt()
	If ready && !Channel().AwaitingPlayer()
		Pick("interrupt")
	EndIf
EndFunction

Function Open()
	boxOpen = true
	ReadServerSide()
	bool again = true
	While again
		MantellaConversation c = Talk()
		If c
			again = Run(c, SkyMessage.ShowArray(BoxText(), Buttons(c)))
		Else
			again = false
		EndIf
	EndWhile
	boxOpen = false
EndFunction

string Function BoxText()
	string text = "What do you want to do in this talk?"
	If voicePick == "whisper"
		text += "\n\nYou whisper your next line."
	ElseIf voicePick == "shout"
		text += "\n\nYou shout your next line."
	EndIf
	If ready && vision
		text += "\n\nLook around: they see what's on your screen with your next line."
	EndIf
	Return text
EndFunction

; What can be done right now; "Close" is always last.
string[] Function Buttons(MantellaConversation akTalk)
	string[] all = new string[11]
	int n = 0
	If ready
		If !Channel().AwaitingPlayer()
			all[n] = "Interrupt"
			n += 1
		EndIf
		If voicePick != ""
			all[n] = "Say it normally"
			n += 1
		EndIf
		If voicePick != "whisper" && NpcCount(akTalk) >= 2
			all[n] = "Whisper to " + FocusNpc(akTalk).GetDisplayName()
			n += 1
		EndIf
		If voicePick != "shout"
			all[n] = "Shout"
			n += 1
		EndIf
		If vision
			all[n] = "Look around"
			n += 1
		EndIf
		If FollowerLeftOut(akTalk)
			all[n] = "Bring my companions"
			n += 1
		EndIf
	EndIf
	all[n] = "Remember this moment"
	n += 1
	all[n] = "Commands..."
	all[n + 1] = "End the talk"
	all[n + 2] = "Close"
	Return PapyrusUtil.SliceStringArray(all, 0, n + 2)
EndFunction

; Does what was picked; true when the first box is to open again (Back).
bool Function Run(MantellaConversation akTalk, string asPick)
	If asPick == "Interrupt"
		Interrupt()
	ElseIf asPick == "Say it normally"
		SetVoice("normal", "")
	ElseIf asPick == "Shout"
		WriteNear(akTalk)
		SetVoice("shout", "")
		Debug.Notification("You shout your next line.")
	ElseIf asPick == "Look around"
		Pick("look")
		Debug.Notification("They look around with your next line.")
	ElseIf asPick == "Remember this moment"
		If vision
			Pick("look")
		EndIf
		akTalk.AddIngameEvent(RememberLine())  ; in the talk at once: the moment is kept whatever happens next
		Debug.Notification("This moment will be remembered.")
		boxOpen = false  ; the wait for their turn can take a while; the key works meanwhile
		If MLW_Command.WaitForPlayerTurn(akTalk, Channel())
			MLW_Command.RequestEventTurn(akTalk, Channel())
		EndIf
	ElseIf asPick == "Bring my companions"
		akTalk.AddTeammatesInEarshot()
	ElseIf asPick == "Commands..."
		Return RunCommand(akTalk, SkyMessage.ShowArray("Commands for this talk", CommandButtons(akTalk)))
	ElseIf asPick == "End the talk"
		akTalk.EndConversation()
	ElseIf StringUtil.Find(asPick, "Whisper to ") == 0
		Whisper(FocusNpc(akTalk))
	EndIf
	Return false
EndFunction

; The Hub's side finds this line in the talk (memory_flags.py _MOMENT) and keeps the talk as a moment.
string Function RememberLine()
	Return "The player asks everyone here to remember this moment: " + PlaceName() + ", " + TimeWord() + WeatherWord() + "."
EndFunction

string Function PlaceName()
	Location place = PlayerRef.GetCurrentLocation()
	If place && place.GetName() != ""
		Return place.GetName()
	EndIf
	If PlayerRef.IsInInterior()
		Return PlayerRef.GetParentCell().GetName()
	EndIf
	Return "out in the wild"
EndFunction

int Function HourNow()
	float days = Utility.GetCurrentGameTime()
	Return ((days - Math.Floor(days)) * 24.0) as int
EndFunction

string Function TimeWord()
	int hour = HourNow()
	If hour < 5 || hour >= 22
		Return "at night"
	ElseIf hour < 8
		Return "at dawn"
	ElseIf hour < 17
		Return "by day"
	ElseIf hour < 20
		Return "at dusk"
	EndIf
	Return "in the evening"
EndFunction

string Function WeatherWord()
	string now = WeatherNow()
	If now == "rain"
		Return ", in the rain"
	ElseIf now == "snow"
		Return ", in the snow"
	EndIf
	Return ""
EndFunction

; "" indoors or in plain weather, else rain or snow.
string Function WeatherNow()
	Weather now = Weather.GetCurrentWeather()
	If !now || PlayerRef.IsInInterior()
		Return ""
	ElseIf now.GetClassification() == 2
		Return "rain"
	ElseIf now.GetClassification() == 3
		Return "snow"
	EndIf
	Return ""
EndFunction

bool Function LocationIs(int aiKeyword)
	Location place = PlayerRef.GetCurrentLocation()
	Keyword kind = Game.GetFormFromFile(aiKeyword, "Skyrim.esm") as Keyword
	Return place && kind && place.HasKeyword(kind)
EndFunction

; Where and when this talk is, for moments and stories on Mantella's side (moments.py).
Function WriteHere()
	JsonUtil.SetStringValue(HERE, "weather", WeatherNow())
	JsonUtil.SetIntValue(HERE, "outdoors", (!PlayerRef.IsInInterior()) as int)
	JsonUtil.SetIntValue(HERE, "dungeon", LocationIs(0x0130DB) as int)  ; LocTypeDungeon
	JsonUtil.SetIntValue(HERE, "inn", LocationIs(0x01CB87) as int)      ; LocTypeInn
	JsonUtil.SetIntValue(HERE, "hour", HourNow())
	JsonUtil.SetIntValue(HERE, "fight", fighting as int)
	JsonUtil.Save(HERE)
EndFunction

Function Whisper(Actor akNpc)
	string name = akNpc.GetDisplayName()
	If PlayerRef.GetDistance(akNpc) > WHISPER_UNITS
		Debug.Notification("Step closer to " + name + " before you whisper.")
	Else
		Debug.Notification("You whisper your next line to " + name + ".")
	EndIf
	SetVoice("whisper", name)
EndFunction

Function SetVoice(string asVoice, string asTo)
	Pick(asVoice, asTo)
	lineDue = false
	voicePick = asVoice
	If asVoice == "normal"
		voicePick = ""
	EndIf
EndFunction

string[] Function CommandButtons(MantellaConversation akTalk)
	Actor npc = FocusNpc(akTalk)
	string[] all = new string[6]
	all[0] = "Absolute Command"
	all[1] = "Add an event"
	int n = 2
	If MLW_Release.WasCommanded(npc)
		all[n] = "Release from commands"
		n += 1
	EndIf
	If MLW_Common.PluginLoaded("Mantella Living World - Arousal.esp") && !MLW_Common.IsMinor(npc)
		all[n] = "Temperament"
		n += 1
	EndIf
	If MLW_Console.IsOn()
		all[n] = "Console command"
		n += 1
	EndIf
	all[n] = "Back"
	Return PapyrusUtil.SliceStringArray(all, 0, n)
EndFunction

bool Function RunCommand(MantellaConversation akTalk, string asPick)
	If asPick == "Back"
		Return true
	EndIf
	Utility.Wait(0.2)  ; the text boxes open only once this box has closed
	Actor npc = FocusNpc(akTalk)
	If asPick == "Absolute Command"
		MLW_Command.Give()
	ElseIf asPick == "Add an event"
		AddEvent(akTalk)
	ElseIf asPick == "Release from commands"
		MLW_Release.Ask(npc)
	ElseIf asPick == "Temperament"
		MLW_Setup setup = Game.GetFormFromFile(0x000821, HUB_PLUGIN) as MLW_Setup
		setup.PickTemperament(npc)
	ElseIf asPick == "Console command"
		MLW_Console.Give()
	EndIf
	Return false
EndFunction

; What Mantella's own custom event key does.
Function AddEvent(MantellaConversation akTalk)
	UIExtensions.InitMenu("UITextEntryMenu")
	UIExtensions.OpenMenu("UITextEntryMenu")
	string text = UIExtensions.GetMenuResultString("UITextEntryMenu")
	If MLW_Command.HasText(text)
		akTalk.AddIngameEvent(text + "\n")
	EndIf
EndFunction

; ---------------------------------------------------------------------------
; Who is here
; ---------------------------------------------------------------------------

int Function NpcCount(MantellaConversation akTalk)
	Return akTalk.CountActorsInConversation() - 1  ; the player is one of them
EndFunction

; The NPC of this talk the player aims at, else the nearest one.
Actor Function FocusNpc(MantellaConversation akTalk)
	Actor aim = Game.GetCurrentCrosshairRef() as Actor
	Actor nearest = None
	int i = 0
	While i < akTalk.CountActorsInConversation()
		Actor npc = akTalk.GetActorInConversationByIndex(i)
		If npc && npc != PlayerRef
			If npc == aim
				Return npc
			EndIf
			If !nearest || PlayerRef.GetDistance(npc) < PlayerRef.GetDistance(nearest)
				nearest = npc
			EndIf
		EndIf
		i += 1
	EndWhile
	Return nearest
EndFunction

; Awake people around the player, nearest talk range of a shout.
Actor[] Function Around()
	Return MiscUtil.ScanCellNPCs(PlayerRef, SHOUT_JOIN_UNITS)
EndFunction

bool Function FollowerLeftOut(MantellaConversation akTalk)
	Actor[] people = Around()
	MLW_Channel ch = Channel()
	int i = 0
	While i < people.Length
		If people[i] && people[i] != PlayerRef && people[i].IsPlayerTeammate() && !ch.InMantellaTalk(people[i])
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

; Who could answer a shout: Mantella's side picks the ones the line names (shout_join.json).
Function WriteNear(MantellaConversation akTalk)
	JsonUtil.ClearAll(NEAR)
	StorageUtil.FormListClear(self, "MLW_ShoutNear")
	If JsonUtil.GetIntValue(SWITCHES, "shout_joins", 1) == 1
		Actor[] people = Around()
		MLW_Channel ch = Channel()
		int i = 0
		While i < people.Length
			Actor npc = people[i]
			If npc && npc != PlayerRef && npc.GetSleepState() != 3 && !npc.IsUnconscious() && !npc.IsHostileToActor(PlayerRef) && !npc.GetCurrentScene() && !ch.InMantellaTalk(npc)
				JsonUtil.StringListAdd(NEAR, "name", npc.GetDisplayName())
				StorageUtil.FormListAdd(self, "MLW_ShoutNear", npc)
			EndIf
			i += 1
		EndWhile
		shoutUntil = Utility.GetCurrentRealTime() + 120.0
	EndIf
	JsonUtil.Save(NEAR)
EndFunction

; The people the shout named (their places in shout_near.json) come into the talk, and the NPCs react once.
Function JoinCalled(MantellaConversation akTalk)
	If shoutUntil <= 0.0
		Return
	EndIf
	If Utility.GetCurrentRealTime() > shoutUntil
		shoutUntil = 0.0
		Return
	EndIf
	Fresh(COMING)
	string stamp = JsonUtil.GetStringValue(COMING, "key")
	If stamp == "" || stamp == StorageUtil.GetStringValue(self, "MLW_ShoutSeen")
		Return
	EndIf
	StorageUtil.SetStringValue(self, "MLW_ShoutSeen", stamp)
	shoutUntil = 0.0
	string names = ""
	int i = 0
	While i < JsonUtil.IntListCount(COMING, "who") && i < MAX_JOIN
		Actor npc = StorageUtil.FormListGet(self, "MLW_ShoutNear", JsonUtil.IntListGet(COMING, "who", i)) as Actor
		If npc && !npc.IsDead()
			Actor[] one = new Actor[1]
			one[0] = npc
			akTalk.AddActorsToConversation(one)
			If names != ""
				names += "|"
			EndIf
			names += npc.GetDisplayName()
		EndIf
		i += 1
	EndWhile
	If names != ""
		MLW_Command.AskForTurn(akTalk, Channel(), MLW_Command.ListNames(names) + " heard the shout and joined the talk.")
	EndIf
EndFunction

; ---------------------------------------------------------------------------
; The picks file
; ---------------------------------------------------------------------------

Function Pick(string asWhat, string asText = "")
	JsonUtil.StringListAdd(PICKS, "key", Utility.GetCurrentRealTime() + "-" + Utility.RandomInt(0, 999999))
	JsonUtil.StringListAdd(PICKS, "do", asWhat)
	JsonUtil.StringListAdd(PICKS, "text", asText)
	While JsonUtil.StringListCount(PICKS, "key") > MAX_PICKS
		JsonUtil.StringListRemoveAt(PICKS, "key", 0)
		JsonUtil.StringListRemoveAt(PICKS, "do", 0)
		JsonUtil.StringListRemoveAt(PICKS, "text", 0)
	EndWhile
	JsonUtil.Save(PICKS)
EndFunction

; Drops PapyrusUtil's copy of a file Mantella's side writes: Load alone keeps the old one.
Function Fresh(string asFile)
	JsonUtil.Unload(asFile, false, false)
	JsonUtil.Load(asFile)
EndFunction

Function ReadServerSide()
	Fresh(SERVER_SIDE)
	ready = JsonUtil.GetIntValue(SERVER_SIDE, "ready", 0) == 1
	vision = JsonUtil.GetIntValue(SERVER_SIDE, "vision", 0) == 1
EndFunction

; ---------------------------------------------------------------------------
; Watching the talk
; ---------------------------------------------------------------------------

Event OnTalkStarted()
	StartWatching()
EndEvent

Event OnTalkEnded()
	If !Talk()  ; the Ended event of the last talk can come after the next one has started
		StopWatching()
	EndIf
EndEvent

Function StartWatching()
	watching = true
	voicePick = ""
	leftTicks = 0
	shoutUntil = 0.0
	fighting = InFight(Talk())
	aimed = None
	written = None
	WriteHere()
	JsonUtil.ClearAll(POINTING)
	JsonUtil.Save(POINTING)
	RegisterForCrosshairRef()
	RegisterForSingleUpdate(1.0)
EndFunction

Function StopWatching()
	watching = false
	voicePick = ""
	UnregisterForCrosshairRef()
	UnregisterForUpdate()
EndFunction

Event OnCrosshairRefChange(ObjectReference akRef)
	aimed = akRef
EndEvent

Event OnUpdate()
	MantellaConversation c = Talk()
	If !c
		StopWatching()
		Return
	EndIf
	MLW_Channel ch = Channel()
	If !ready
		ReadServerSide()
	EndIf
	If voicePick != ""
		If ch.AwaitingPlayer()
			lineDue = true
		ElseIf lineDue
			voicePick = ""  ; the line has been said
		EndIf
	EndIf
	WritePointing(ch)
	CheckFight(c, ch)
	If !CheckLeft(c, ch)
		JoinCalled(c)
	EndIf
	If watching
		RegisterForSingleUpdate(1.0)
	EndIf
EndEvent

bool Function InFight(MantellaConversation akTalk)
	int i = 0
	While akTalk && i < akTalk.CountActorsInConversation()
		Actor one = akTalk.GetActorInConversationByIndex(i)
		If one && one.IsInCombat()
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

; A fight breaks out: the rest of the reply is dropped and the NPCs get one short turn about it. Once per fight, and not
; again within FIGHT_PAUSE_SECONDS.
Function CheckFight(MantellaConversation akTalk, MLW_Channel akChannel)
	bool now = InFight(akTalk)
	bool started = now && !fighting
	fighting = now
	If !started || !ready || JsonUtil.GetIntValue(SWITCHES, "fight_cuts_in", 1) != 1
		Return
	EndIf
	Actor enemy = PlayerRef.GetCombatTarget()
	If !enemy  ; the attackers went for someone else in the talk first
		enemy = FocusNpc(akTalk).GetCombatTarget()
		If enemy == PlayerRef
			enemy = None
		EndIf
	EndIf
	float time = Utility.GetCurrentRealTime()
	If (enemy && akChannel.InMantellaTalk(enemy)) || (time >= lastFight && time - lastFight < FIGHT_PAUSE_SECONDS)
		Return
	EndIf
	lastFight = time
	If !akChannel.AwaitingPlayer()
		Pick("danger")
	EndIf
	MLW_Command.AskForTurn(akTalk, akChannel, FightLine(enemy))
EndFunction

string Function FightLine(Actor akEnemy)
	If !akEnemy
		Return "A fight breaks out."
	ElseIf akEnemy.HasKeywordString("ActorTypeDragon")
		Return "A dragon attacks."
	EndIf
	Return "A fight breaks out with " + akEnemy.GetDisplayName() + "."
EndFunction

; The player walks away from everyone in the talk: the last line is a goodbye. Never with a follower in it, in a fight,
; or while the gap is closing (an NPC leading the way). True when the talk is ending.
bool Function CheckLeft(MantellaConversation akTalk, MLW_Channel akChannel)
	Actor nearest = FocusNpc(akTalk)
	If !nearest || fighting || boxOpen || JsonUtil.GetIntValue(SWITCHES, "walk_away_ends", 1) != 1 || AnyFollower(akTalk)
		leftTicks = 0
		Return false
	EndIf
	float distance = NearestDistance(akTalk)
	If distance < LEFT_UNITS
		leftTicks = 0
		Return false
	EndIf
	If leftTicks == 0
		leftFrom = distance
		leftX = PlayerRef.GetPositionX()
		leftY = PlayerRef.GetPositionY()
	EndIf
	leftTicks += 1
	If leftTicks < LEFT_TICKS || distance <= leftFrom
		Return false
	EndIf
	float walkedX = PlayerRef.GetPositionX() - leftX
	float walkedY = PlayerRef.GetPositionY() - leftY
	If walkedX * walkedX + walkedY * walkedY < WALKED_UNITS * WALKED_UNITS
		Return false  ; they walked on, the player did not
	EndIf
	leftTicks = 0
	If !ready || distance > GONE_UNITS
		akTalk.EndConversation()
		Return true
	EndIf
	Pick("leave")
	If akChannel.AwaitingPlayer()
		akChannel.TurnRequested()
		akTalk.RequestContinueConversation()
	EndIf
	Return true
EndFunction

bool Function AnyFollower(MantellaConversation akTalk)
	int i = 0
	While i < akTalk.CountActorsInConversation()
		Actor npc = akTalk.GetActorInConversationByIndex(i)
		If npc && npc != PlayerRef && npc.IsPlayerTeammate()
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

float Function NearestDistance(MantellaConversation akTalk)
	float nearest = 1000000.0
	int i = 0
	While i < akTalk.CountActorsInConversation()
		Actor npc = akTalk.GetActorInConversationByIndex(i)
		If npc && npc != PlayerRef && PlayerRef.GetDistance(npc) < nearest
			nearest = PlayerRef.GetDistance(npc)
		EndIf
		i += 1
	EndWhile
	Return nearest
EndFunction

; ---------------------------------------------------------------------------
; What the player aims at
; ---------------------------------------------------------------------------

; Written once when it changes; the file's own time tells Mantella's side how long ago the player looked away.
Function WritePointing(MLW_Channel akChannel)
	ObjectReference target = aimed
	If target && akChannel.InMantellaTalk(target as Actor)
		target = None  ; the one they talk to is never "this"
	EndIf
	If target == written
		Return
	EndIf
	written = target
	If target
		Actor person = target as Actor
		JsonUtil.SetStringValue(POINTING, "name", target.GetDisplayName())
		JsonUtil.SetStringValue(POINTING, "kind", KindOf(target))
		JsonUtil.SetIntValue(POINTING, "dead", (person && person.IsDead()) as int)
		JsonUtil.SetStringValue(POINTING, "owner", OwnerOf(target))
	EndIf
	JsonUtil.SetIntValue(POINTING, "gone", (!target) as int)
	JsonUtil.Save(POINTING)
EndFunction

string Function KindOf(ObjectReference akRef)
	If akRef as Actor
		Return "person"
	EndIf
	int type = akRef.GetBaseObject().GetType()
	If type == 28
		Return "container"
	ElseIf type == 29
		Return "door"
	ElseIf type == 38 || type == 39
		Return "plant"
	ElseIf type == 24 || type == 40
		Return "object"
	EndIf
	Return "item"
EndFunction

string Function OwnerOf(ObjectReference akRef)
	ActorBase owner = akRef.GetActorOwner()
	If owner
		Return owner.GetName()
	EndIf
	Return ""
EndFunction
