Scriptname MantellaWheel Hidden
{The Conversation Wheel with Living World's options in it: one hotkey opens a wheel, an option always keeps its place, and one
that cannot be used now is grey and says why. Replaces Mantella Remake's script of the same name.
What the player wants is said in a talk: the wheel only starts it. See MLWR_Ask, MLWR_WheelParty, MLWR_WheelWorld, MLWR_WheelHub.}

; The rings. The first one is what the hotkey opens
int Function RING_FIRST() global
    return 0
EndFunction
int Function RING_MORE() global
    return 1
EndFunction
int Function RING_ORDERS() global
    return 2
EndFunction

; What a wheel option does. 1 to 17 are Mantella Remake's own numbers
int Function ACTION_TALK_TO_PARTY() global
    return 1
EndFunction
int Function ACTION_TALK_TO_TARGET() global
    return 2
EndFunction
int Function ACTION_START_NPC_EVENT() global
    return 5
EndFunction
int Function ACTION_INTERRUPT() global ; Also how a bystander steps into an NPC Event
    return 6
EndFunction
int Function ACTION_JOIN() global ; Joins a conversation between NPCs
    return 7
EndFunction
int Function ACTION_SHOW() global ; The NPCs get a picture of what the player sees now. See MantellaConversation.RequestShow
    return 9
EndFunction
int Function ACTION_PRIVATE() global ; Shout off: nobody new joins (see MantellaConversation.SetShout)
    return 11
EndFunction
int Function ACTION_TELL_EVERYONE() global
    return 12
EndFunction
int Function ACTION_NPC_INITIATIVE() global ; Someone nearby with a reason to talk walks up to the player
    return 13
EndFunction
int Function ACTION_CONVERSATION_EVENT() global
    return 14
EndFunction
int Function ACTION_NEARBY_EVENT() global
    return 15
EndFunction
int Function ACTION_RANDOM_EVENT() global
    return 16
EndFunction
int Function ACTION_VANILLA_DIALOGUES() global
    return 17
EndFunction
int Function ACTION_MORE() global
    return 101
EndFunction
int Function ACTION_ORDERS() global
    return 102
EndFunction
int Function ACTION_ASK_ALONG() global
    return 103
EndFunction
int Function ACTION_DEAL() global
    return 104
EndFunction
int Function ACTION_LESS_CHATTER() global
    return 105
EndFunction
int Function ACTION_DIRECT() global
    return 106
EndFunction
int Function ACTION_WAIT_OR_FOLLOW() global ; The first of the orders: RunOrder does this one and all after it
    return 111
EndFunction
int Function ACTION_COME_HERE() global
    return 112
EndFunction
int Function ACTION_FIGHT_STYLE() global
    return 113
EndFunction
int Function ACTION_FIGHT_PLAN() global
    return 114
EndFunction
int Function ACTION_GEAR() global
    return 115
EndFunction
int Function ACTION_KEEP_SAFE() global
    return 116
EndFunction
int Function ACTION_RELAX() global
    return 117
EndFunction
int Function ACTION_PART_WAYS() global
    return 118
EndFunction

string Function COMPANIONS_KEY() global ; StorageUtil form list on the player, saved with the game
    return "Mantella_Companions"
EndFunction

float Function COMPANION_RANGE() global ; 20 meters, in game units
    return 20.0 * 71.0210
EndFunction

int Function MAX_COMPANIONS() global ; The nearest ones are taken
    return 6
EndFunction

int Function GREY() global ; The label of an option that can't be used now
    return 0x707070
EndFunction

; The wheel's slot for a place counted clockwise from the top right (0 to 7). UIWheelMenu has four slots on each side and
; counts both from top to bottom: 0-3 left, 4-7 right
int Function SlotForPlace(int place) global
    if place < 4
        return 4 + place
    endIf
    return 7 - place
EndFunction

; Opens the wheel, then the ring that was picked on it, and runs the picked option. Called by MantellaRepository, which closes
; the wheel when the hotkey is let go
Function Open(MantellaRepository repository) global
    MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
    Actor target = LookedAt()
    int ring = RING_FIRST()
    int picked = 0
    string reason = ""
    bool isOpen = true
    while isOpen
        int[] actions = new int[8]
        string[] reasons = new string[8]
        ; Only quick checks while a ring is built, so it shows right away
        UIMenuBase wheel = UIExtensions.GetMenu("UIWheelMenu", true)
        FillRing(ring, wheel, actions, reasons, repository, conversation, target)
        int choice = ShowRing(wheel, repository, target)
        picked = 0
        reason = ""
        if choice >= 0 && choice <= 7
            picked = actions[choice]
            reason = reasons[choice]
        endIf
        ring = RingOf(picked)
        isOpen = ring != RING_FIRST()
        if isOpen && !repository.NextWheelRing()
            isOpen = false
            picked = 0
        endIf
    endWhile
    repository.WheelFinished() ; The wheel can open again while the option runs
    if reason != ""
        Debug.Notification(reason)
    elseIf picked != 0
        RunAction(picked, repository, conversation, target)
    endIf
EndFunction

; The living person the player looks at, or None
Actor Function LookedAt() global
    Actor target = Game.GetCurrentCrosshairRef() as Actor
    if target && (target == Game.GetPlayer() || target.IsDead() || target.IsDisabled())
        return None
    endIf
    return target
EndFunction

; Shows the ring until an option is picked or the wheel is closed. Returns the picked slot; -1 or 255 for none
int Function ShowRing(UIMenuBase wheel, MantellaRepository repository, Actor target) global
    int returned = wheel.OpenMenu(target)
    ; MantellaRepository knows what was picked. UIWheelMenu's own answer is only used if a choice made with Activate
    ; hasn't reached MantellaRepository yet. When the wheel was closed without a choice, that answer is an old choice
    int choice = repository.GetWheelChoice()
    if choice < 0 && !repository.WasWheelCancelled()
        return returned
    endIf
    return choice
EndFunction

; The ring an option opens; RING_FIRST for an option that does something itself
int Function RingOf(int actionId) global
    if actionId == ACTION_MORE()
        return RING_MORE()
    elseIf actionId == ACTION_ORDERS()
        return RING_ORDERS()
    endIf
    return RING_FIRST()
EndFunction

Function FillRing(int ring, UIMenuBase wheel, int[] actions, string[] reasons, MantellaRepository repository, MantellaConversation conversation, Actor target) global
    string firstText = ""
    if ring == RING_MORE()
        firstText = FillMore(wheel, actions, reasons, repository, conversation)
    elseIf ring == RING_ORDERS()
        firstText = FillOrders(wheel, actions, reasons, target)
    else
        firstText = FillFirst(wheel, actions, reasons, conversation, target)
    endIf
    int startSlot = SlotForPlace(0)
    wheel.SetPropertyInt("lastIndex", startSlot)
    repository.SetWheelStart(startSlot, firstText)
EndFunction

; Each Fill function puts an option in all eight places, always the same one in the same place, and returns the text of the first
string Function FillFirst(UIMenuBase wheel, int[] actions, string[] reasons, MantellaConversation conversation, Actor target) global
    bool isRunning = conversation.IsRunning()
    bool isPlayerIn = isRunning && conversation.IsPlayerInConversation()
    string outside = Unless(!isRunning || isPlayerIn, "Join the talk first")
    string nobody = outside
    if nobody == "" && !target
        nobody = "Look at someone first"
    endIf

    string firstText = ""
    if isPlayerIn
        firstText = AddOption(wheel, actions, reasons, 0, "Interrupt", "Stop them, your turn", ACTION_INTERRUPT())
    elseIf isRunning && conversation.IsNpcEvent()
        firstText = AddOption(wheel, actions, reasons, 0, "Step in", "Step into the scene", ACTION_INTERRUPT())
    elseIf isRunning
        firstText = AddOption(wheel, actions, reasons, 0, "Join", "Join their talk", ACTION_JOIN())
    else
        firstText = AddOption(wheel, actions, reasons, 0, "Talk", "Start a talk", ACTION_TALK_TO_TARGET(), nobody)
    endIf
    AddOption(wheel, actions, reasons, 1, "Tell everyone", "Say it so all can hear", ACTION_TELL_EVERYONE(), outside)
    AddOption(wheel, actions, reasons, 2, "Approach", "Have someone come over", ACTION_NPC_INITIATIVE(), Unless(!isRunning, "Not during a talk"))
    AddOption(wheel, actions, reasons, 3, "Show", "Show what you see", ACTION_SHOW(), Unless(isPlayerIn, "Only during a talk"))
    AddOption(wheel, actions, reasons, 4, "My party", "Talk to your whole party", ACTION_TALK_TO_PARTY(), outside)
    if target && MLWR_Modules.MissingForParty() == "" && MLWR_WheelParty.InParty(target)
        AddOption(wheel, actions, reasons, 5, "Orders...", "Tell them what to do", ACTION_ORDERS())
    else
        AddOption(wheel, actions, reasons, 5, "Ask along", "Ask them to follow you", ACTION_ASK_ALONG(), WhyNotAlong(nobody, target))
    endIf
    AddOption(wheel, actions, reasons, 6, "Make a deal", "Buy, borrow, pay, settle", ACTION_DEAL(), WhyNoDeal(nobody))
    AddOption(wheel, actions, reasons, 7, "More...", "Events, quiet, private", ACTION_MORE())
    return firstText
EndFunction

string Function WhyNotAlong(string nobody, Actor target) global
    string missing = MLWR_Modules.MissingForParty()
    if missing != ""
        return missing
    elseIf nobody != ""
        return nobody
    endIf
    return MLWR_WheelParty.CannotAsk(target)
EndFunction

string Function WhyNoDeal(string nobody) global
    string missing = MLWR_Modules.MissingForWorld()
    if missing != ""
        return missing
    endIf
    return nobody
EndFunction

string Function FillMore(UIMenuBase wheel, int[] actions, string[] reasons, MantellaRepository repository, MantellaConversation conversation) global
    bool isRunning = conversation.IsRunning()
    bool isPlayerIn = isRunning && conversation.IsPlayerInConversation()
    string noEvent = Unless(isPlayerIn, "Only during a talk")
    if noEvent == "" && conversation.IsEventPending()
        noEvent = "Wait for the event first"
    endIf
    string noPrivate = noEvent
    if noPrivate == ""
        noPrivate = Unless(conversation.IsShouting(), "Private already")
    endIf
    string noHub = MLWR_Modules.MissingForHub()
    string chatterText = "Fewer remarks"
    if noHub == "" && MLWR_WheelHub.IsCalm()
        chatterText = "Bring the remarks back"
    endIf
    string dialogueText = "Remember normal dialogue"
    if repository.enableVanillaDialogueAwareness
        dialogueText = "Forget normal dialogue"
    endIf

    string firstText = AddOption(wheel, actions, reasons, 0, "To us", "Something happens to us", ACTION_CONVERSATION_EVENT(), noEvent)
    AddOption(wheel, actions, reasons, 1, "Around us", "Something happens nearby", ACTION_NEARBY_EVENT(), noEvent)
    AddOption(wheel, actions, reasons, 2, "Surprise", "Anything can happen", ACTION_RANDOM_EVENT(), noEvent)
    AddOption(wheel, actions, reasons, 3, "A scene", "Watch people nearby", ACTION_START_NPC_EVENT(), Unless(!isRunning, "Not during a talk"))
    AddOption(wheel, actions, reasons, 4, "Private", "Nobody else joins", ACTION_PRIVATE(), noPrivate)
    AddOption(wheel, actions, reasons, 5, "Less chatter", chatterText, ACTION_LESS_CHATTER(), noHub)
    AddOption(wheel, actions, reasons, 6, "Game dialogue", dialogueText, ACTION_VANILLA_DIALOGUES(), Unless(repository.IsHeardLinesInstalled(), "Needs MantellaHeardLines"))
    AddOption(wheel, actions, reasons, 7, "Direct", "Say what happens, or what they believe", ACTION_DIRECT(), noEvent)
    if isPlayerIn
        repository.SetWheelEventScan(conversation) ; Started once the wheel is on screen (MantellaRepository.OnWheelShown)
    endIf
    return firstText
EndFunction

; Only opened for someone in the party, so the Followers module and its framework are there
string Function FillOrders(UIMenuBase wheel, int[] actions, string[] reasons, Actor target) global
    string waitText = "Wait here"
    if target.GetActorValue("WaitingForPlayer") > 0
        waitText = "Come along again"
    endIf
    string firstText = AddOption(wheel, actions, reasons, 0, "Wait, follow", waitText, ACTION_WAIT_OR_FOLLOW())
    AddOption(wheel, actions, reasons, 1, "Come here", "Call your party to you", ACTION_COME_HERE())
    AddOption(wheel, actions, reasons, 2, "Fight style", "Blade, bow, magic or no fighting", ACTION_FIGHT_STYLE())
    AddOption(wheel, actions, reasons, 3, "Fight plan", "Agree who does what", ACTION_FIGHT_PLAN(), Unless(!Game.GetPlayer().IsInCombat(), "Not during a fight"))
    AddOption(wheel, actions, reasons, 4, "Gear", "What they wear and carry", ACTION_GEAR())
    AddOption(wheel, actions, reasons, 5, "Keep safe", "Hold something for you", ACTION_KEEP_SAFE(), MLWR_Modules.MissingForWorld())
    AddOption(wheel, actions, reasons, 6, "Take a rest", "Sit down and rest", ACTION_RELAX())
    AddOption(wheel, actions, reasons, 7, "Part ways", "Leave your party", ACTION_PART_WAYS())
    return firstText
EndFunction

; The reason an option can't be used, or "" when it can
string Function Unless(bool isPossible, string reason) global
    if isPossible
        return ""
    endIf
    return reason
EndFunction

; Puts an option in its place (0 to 7, clockwise from the top right). The label is on the wheel, the text shows in the middle
; while the option is pointed at: the reason instead, for an option that can't be used now. Returns that text.
; Grey options stay "enabled" for UIWheelMenu: it hides a disabled one and never points at it, so the reason couldn't be read
string Function AddOption(UIMenuBase wheel, int[] actions, string[] reasons, int place, string label, string text, int actionId, string reason = "") global
    int slot = SlotForPlace(place)
    actions[slot] = actionId
    reasons[slot] = reason
    string shown = text
    if reason != ""
        shown = reason
        wheel.SetPropertyIndexInt("optionTextColor", slot, GREY())
    endIf
    wheel.SetPropertyIndexString("optionLabelText", slot, label)
    wheel.SetPropertyIndexString("optionText", slot, shown)
    wheel.SetPropertyIndexBool("optionEnabled", slot, true)
    return shown
EndFunction

Function RunAction(int actionId, MantellaRepository repository, MantellaConversation conversation, Actor target) global
    if actionId >= ACTION_WAIT_OR_FOLLOW()
        RunOrder(actionId, repository, conversation, target)
        return
    endIf
    Actor player = Game.GetPlayer()
    if actionId == ACTION_TALK_TO_TARGET()
        repository.MantellaSpell.Cast(player, target) ; The same as the Start / Add hotkey
    elseIf actionId == ACTION_INTERRUPT()
        if conversation.IsRunning()
            conversation.RequestInterrupt()
        endIf
    elseIf actionId == ACTION_JOIN()
        JoinTalk(conversation)
    elseIf actionId == ACTION_TELL_EVERYONE()
        TellEveryone(repository, conversation)
    elseIf actionId == ACTION_NPC_INITIATIVE()
        player.SendModEvent("Mantella_NpcInitiativeHotkey") ; The same as the NPC Initiative hotkey. The check lives in MantellaListenerScript
    elseIf actionId == ACTION_SHOW()
        ShowWhatYouSee(conversation)
    elseIf actionId == ACTION_TALK_TO_PARTY()
        if conversation.IsRunning()
            AddCompanions(repository, conversation)
        else
            StartWithCompanions(repository, conversation)
        endIf
    elseIf actionId == ACTION_ASK_ALONG()
        MLWR_Ask.Ask(repository, conversation, target, player.GetDisplayName() + " asks " + target.GetDisplayName() + " to travel along with them.")
    elseIf actionId == ACTION_DEAL()
        MLWR_Ask.Ask(repository, conversation, target, player.GetDisplayName() + " has a matter of gold or goods to settle with " + target.GetDisplayName() + ".")
    elseIf actionId == ACTION_CONVERSATION_EVENT()
        conversation.RequestConversationEvent("conversation")
    elseIf actionId == ACTION_NEARBY_EVENT()
        conversation.RequestConversationEvent("nearby")
    elseIf actionId == ACTION_RANDOM_EVENT()
        conversation.RequestConversationEvent("random")
    elseIf actionId == ACTION_START_NPC_EVENT()
        player.SendModEvent("Mantella_NpcEventHotkey") ; The same as the NPC Event hotkey. The check lives in MantellaListenerScript
    elseIf actionId == ACTION_PRIVATE()
        conversation.SetShout(false)
    elseIf actionId == ACTION_LESS_CHATTER()
        MLWR_WheelHub.ToggleCalm()
    elseIf actionId == ACTION_VANILLA_DIALOGUES()
        ToggleGameDialogue(repository)
    elseIf actionId == ACTION_DIRECT()
        MLWR_WheelHub.Direct(repository, conversation)
    endIf
EndFunction

Function RunOrder(int actionId, MantellaRepository repository, MantellaConversation conversation, Actor target) global
    if actionId == ACTION_WAIT_OR_FOLLOW()
        MLWR_WheelParty.WaitOrFollow(target)
    elseIf actionId == ACTION_COME_HERE()
        MLWR_WheelParty.ComeHere()
    elseIf actionId == ACTION_FIGHT_STYLE()
        MLWR_WheelParty.PickFightStyle(target)
    elseIf actionId == ACTION_FIGHT_PLAN()
        MLWR_Ask.Ask(repository, conversation, target, Game.GetPlayer().GetDisplayName() + " wants to agree with " + target.GetDisplayName() + " on a plan for the next fight: who does what.")
    elseIf actionId == ACTION_GEAR()
        MLWR_WheelParty.OpenGear(target)
    elseIf actionId == ACTION_KEEP_SAFE()
        MLWR_WheelWorld.KeepSafe(target)
    elseIf actionId == ACTION_RELAX()
        MLWR_WheelParty.Relax()
    elseIf actionId == ACTION_PART_WAYS()
        MLWR_WheelParty.PartWays(target)
    endIf
EndFunction

Function JoinTalk(MantellaConversation conversation) global
    if !conversation.IsRunning() || conversation.IsPlayerInConversation()
        return
    endIf
    Actor[] actors = new Actor[1]
    actors[0] = Game.GetPlayer()
    Debug.Notification("Adding player to conversation...")
    conversation.AddActorsToConversation(actors)
EndFunction

; With nobody talking: said to whoever is around. During a talk: from now on anyone nearby can answer or join, and the text box
; opens right away when it is the player's turn
Function TellEveryone(MantellaRepository repository, MantellaConversation conversation) global
    if !conversation.IsRunning()
        MantellaShout.SayToRoom(repository, conversation)
        return
    elseIf !conversation.IsPlayerInConversation()
        return
    endIf
    conversation.SetShout(true)
    if !repository.microphoneEnabled && conversation.IsPlayersTurn()
        if repository.dualInputEnabled
            repository.TypeLine(conversation)
        else
            conversation.GetPlayerTextInput()
        endIf
    endIf
EndFunction

; The picture is of the game window: the wheel must be gone from the screen first
Function ShowWhatYouSee(MantellaConversation conversation) global
    int waited = 0
    while UI.IsMenuOpen("CustomMenu") && waited < 20
        Utility.WaitMenuMode(0.05)
        waited += 1
    endWhile
    Utility.Wait(0.25) ; The wheel fades out
    conversation.RequestShow()
EndFunction

Function ToggleGameDialogue(MantellaRepository repository) global
    repository.SetVanillaDialogues(!repository.enableVanillaDialogueAwareness)
    if repository.enableVanillaDialogueAwareness
        Debug.Notification("People remember the game's own dialogue again")
    else
        Debug.Notification("People no longer remember the game's own dialogue")
    endIf
EndFunction

Function StartWithCompanions(MantellaRepository repository, MantellaConversation conversation) global
    if conversation.IsRunning()
        return ; Started while the wheel was open
    endIf
    Actor[] companions = FindParty(repository, conversation)
    if companions.Length == 0
        Debug.Notification("Nobody from your party is nearby and free to talk")
        return
    endIf
    Actor[] actors = PapyrusUtil.ActorArray(companions.Length + 1)
    actors[0] = Game.GetPlayer()
    int i = 0
    while i < companions.Length
        actors[i + 1] = companions[i]
        i += 1
    endWhile
    Debug.Notification("Starting conversation with " + CompanionNames(companions) + "...")
    conversation.Start()
    conversation.SetGroupStart()
    conversation.StartConversation(actors)
EndFunction

Function AddCompanions(MantellaRepository repository, MantellaConversation conversation) global
    if !conversation.IsRunning()
        return
    endIf
    Actor[] companions = FindParty(repository, conversation)
    if companions.Length == 0
        Debug.Notification("Nobody else from your party is nearby and free to talk")
        return
    endIf
    Debug.Notification("Adding " + CompanionNames(companions) + " to conversation...")
    conversation.AddActorsToConversation(companions)
EndFunction

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;         Companions          ;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

; Who "My party" means: the party of Nether's Follower Framework with the Followers module, else Mantella Remake's companions
Actor[] Function FindParty(MantellaRepository repository, MantellaConversation conversation) global
    if MLWR_Modules.MissingForParty() == ""
        return MLWR_WheelParty.NearbyMembers(conversation)
    endIf
    return FindNearbyCompanions(repository, conversation)
EndFunction

; Your active followers and the people on your companions list who are nearby, free to talk and not in the conversation yet.
; The nearest ones first, at most MAX_COMPANIONS
Actor[] Function FindNearbyCompanions(MantellaRepository repository, MantellaConversation conversation) global
    Actor player = Game.GetPlayer()
    float range = COMPANION_RANGE()
    int maxCount = MAX_COMPANIONS()
    Actor[] found = new Actor[6] ; MAX_COMPANIONS
    float[] distances = new float[6]
    int count = 0
    Actor npc

    Actor[] scanned = MantellaActorChecks.FindNearbyActors(player, range)
    int i = 0
    while i < scanned.Length
        npc = scanned[i]
        if MantellaActorChecks.IsActiveFollower(npc, repository) && IsFreeCompanion(npc, conversation)
            count = InsertByDistance(found, distances, count, maxCount, npc, player.GetDistance(npc))
        endIf
        i += 1
    endWhile

    i = StorageUtil.FormListCount(player, COMPANIONS_KEY())
    while i > 0
        i -= 1
        npc = StorageUtil.FormListGet(player, COMPANIONS_KEY(), i) as Actor
        if npc && npc.Is3DLoaded() && found.Find(npc) < 0 && IsFreeCompanion(npc, conversation)
            float distance = player.GetDistance(npc)
            if distance <= range
                count = InsertByDistance(found, distances, count, maxCount, npc, distance)
            endIf
        endIf
    endWhile

    Actor[] result = PapyrusUtil.ActorArray(count)
    i = 0
    while i < count
        result[i] = found[i]
        i += 1
    endWhile
    return result
EndFunction

bool Function IsFreeCompanion(Actor npc, MantellaConversation conversation) global
    if !MantellaActorChecks.IsAvailableNpc(npc)
        return false
    endIf
    return !conversation.IsRunning() || !conversation.Participants.HasForm(npc)
EndFunction

; Keeps the nearest people in found, sorted by distance. Returns the new count
int Function InsertByDistance(Actor[] found, float[] distances, int count, int maxCount, Actor npc, float distance) global
    int pos = count
    while pos > 0 && distances[pos - 1] > distance
        pos -= 1
    endWhile
    if pos >= maxCount
        return count
    endIf
    int last = count
    if last >= maxCount
        last = maxCount - 1
    endIf
    while last > pos
        found[last] = found[last - 1]
        distances[last] = distances[last - 1]
        last -= 1
    endWhile
    found[pos] = npc
    distances[pos] = distance
    if count < maxCount
        count += 1
    endIf
    return count
EndFunction

string Function CompanionNames(Actor[] companions) global
    string names = ""
    int i = 0
    while i < companions.Length
        if i > 0
            names += ", "
        endIf
        names += companions[i].GetDisplayName()
        i += 1
    endWhile
    return names
EndFunction
