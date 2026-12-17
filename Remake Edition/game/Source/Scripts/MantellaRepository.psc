Scriptname MantellaRepository extends Quest Conditional

Actor Property PlayerRef Auto

Spell property MantellaSpell auto
Spell property MantellaRemoveNpcSpell auto
Spell Property MantellaEndSpell auto
;Faction Property giafac_Sitters  Auto ;gia
;Faction Property giafac_Sleepers  Auto ;gia
;Faction Property giafac_talktome  Auto ;gia
Faction Property giafac_AllowFollower  Auto ;gia
Faction Property giafac_AllowAnger  Auto ;gia
;Faction Property giafac_AllowForgive  Auto ;gia
Faction Property fac_AllowInventory  Auto
Faction Property MantellaCombatTeamA  Auto ; the two sides of a fight started by the Attack action
Faction Property MantellaCombatTeamB  Auto
Faction Property giafac_AllowDialogue  Auto ;gia
Faction Property giafac_Following  Auto ;gia
Faction Property giafac_Mantella  Auto ;gia
quest property gia_FollowerQst auto ;gia


bool property microphoneEnabled auto
bool property useHotkeyToStartMic auto
float property MantellaEffectResponseTimer auto
bool property showReminderMessages auto

int property MantellaStartHotkey auto
int property MantellaListenerTextHotkey auto
int property MantellaEndHotkey auto
int property MantellaCustomGameEventHotkey auto
int property MantellaRadiantHotkey auto
int property MantellaInterruptHotkey auto
int property MantellaNpcInitiativeHotkey auto
int property MantellaNpcEventHotkey auto
int property MantellaWheelHotkey auto
int property MantellaShowHotkey auto ; Show: the NPCs get a picture of what the player sees now

bool property showDialogueItems auto Conditional

bool property radiantEnabled auto
float property radiantDistance auto
float property radiantFrequency auto
bool property showRadiantDialogueMessages auto

bool property npcInitiativeEnabled auto
bool property npcInitiativeOnLocationChange auto
float property npcInitiativeIdleMinutes auto
float property npcInitiativeMinInterval auto
float property npcInitiativeSettleDelay auto
float property npcInitiativeMaxDistance auto
int property npcInitiativeMaxCandidates auto
bool property npcInitiativeIncludeFollowers auto
int property npcInitiativeMaxFollowers auto
bool property npcInitiativeIgnoreLineOfSight auto
bool property showNpcInitiativeMessages auto
bool property npcInitiativeHotkeySkipsThreshold auto

bool property npcEventEnabled auto
float property npcEventFrequency auto ; Minutes
float property npcEventHearingDistance auto ; Meters
bool property npcEventRequireLineOfSight auto
bool property npcEventIncludeFollowers auto ; On by default. A follower in a scene follows the player, so walking away doesn't end it: the scene's line limit does
int property npcEventMaxCandidates auto ; Most People Described: the nearest people the event generator gets the bios and memories of
bool property showNpcEventMessages auto
bool property npcEventAskForHint auto ; A text box asks what should happen when the player starts an NPC Event

; Conversation, Nearby and Random Events: picked on the Conversation Wheel during a conversation. Set up on the Events page.
; Send the Conversation So Far and Include Me are Mantella's own settings (Conversation page)
bool property conversationEventAskForHint auto
bool property nearbyEventAskForHint auto
int property nearbyEventMaxDescribed auto
bool property nearbyEventIncludeFollowers auto
bool property randomEventAskForHint auto
int property randomEventMaxDescribed auto
bool property randomEventIncludeFollowers auto
bool property eventDefaultsAssigned auto ; False on a save the version 18 update never reached, see EnsureEventDefaults
bool property eventFollowerDefaultsAssigned auto ; False on a save that never got the version 20 follower defaults, see EnsureEventDefaults
; Show What Happened on the Events page, one per kind of event, stored the other way round: false (the value of a save that never set it)
; shows the event in a message box, so no default has to be assigned
bool property npcEventHideText auto
bool property conversationEventHideText auto
bool property nearbyEventHideText auto
bool property randomEventHideText auto

; Shout: switched on from the Conversation Wheel. See MantellaShout.
; Most People in Conversation, People Who Must Answer a Group Line and Newcomers Remember are Mantella's own settings (Conversation page)
bool property showShoutMessages auto ; Show Who Joins: "joins the conversation" and "can't join" notes
bool property showShoutCanJoinList auto ; Show Who Can Join: the note listing who can join, when that changes
; Who Can Join: Joining Distance, in meters. Kept under its old name (Hearing Distance decided both before), so saves keep their value.
; Never more than Who Is Nearby's Hearing Distance (MantellaShout.JoinDistance)
float property shoutHearingDistance auto
int property shoutMaxCandidates auto ; Most People Described: of the people who can join, the nearest the Game Master gets the bios and memories of
int property shoutMaxListed auto ; Most People Listed: the nearest people nearby, named to the NPCs. Those of them who can join, the Game Master may pick
bool property shoutRequireLineOfSight auto ; Who Can Join: Must Be in Sight. Kept under its old name, so saves keep their value
; Who Is Nearby: Hearing Distance, in meters: the people the NPCs know are around, who can't all join. 0 in a save from before it: then
; Joining Distance is used (MantellaShout.NearbyDistance)
float property shoutNearbyDistance auto
bool property shoutNearbyRequireLineOfSight auto ; Who Is Nearby: Must Be in Sight. When on, joining needs it too
; Include Followers on the Shout Mode page, stored the other way round: false (the value of a save that never set it) lets followers join, as before
bool property shoutExcludeFollowers auto

string property playerCharacterDescription1 auto
string property playerCharacterDescription2 auto
bool property playerCharacterUsePlayerDescription2 auto
bool property playerCharacterVoicePlayerInput auto
string property playerCharacterVoiceModel auto
bool property playerTrackingUsePCName auto


bool property playerTrackingOnItemAdded auto
bool property playerTrackingOnItemRemoved auto
bool property playerTrackingOnSpellCast auto
bool property playerTrackingOnHit auto
bool property playerTrackingOnObjectEquipped auto
bool property playerTrackingOnObjectUnequipped auto
bool property playerTrackingOnPlayerBowShot auto
bool property playerTrackingOnSit auto
bool property playerTrackingOnGetUp auto

bool property playerTrackingOnLocationChange auto
bool property playerTrackingOnTimeChange auto
bool property playerTrackingOnWeatherChange auto
float property eventRepeatCooldown auto ; Seconds before the same hit, spell cast or bow shot can be added again


bool property playerEquipmentBody auto
bool property playerEquipmentHead auto
bool property playerEquipmentHands auto
bool property playerEquipmentFeet auto
bool property playerEquipmentAmulet auto
bool property playerEquipmentRightHand auto
bool property playerEquipmentLeftHand auto

int property worldID auto


bool property targetTrackingItemAdded auto 
bool property targetTrackingItemRemoved auto
bool property targetTrackingOnSpellCast auto
bool property targetTrackingOnHit auto
bool property targetTrackingOnCombatStateChanged auto
bool property targetTrackingOnObjectEquipped auto
bool property targetTrackingOnObjectUnequipped auto
bool property targetTrackingOnSit auto
bool property targetTrackingOnGetUp auto
bool property targetTrackingAngerState auto

bool property targetEquipmentBody auto
bool property targetEquipmentHead auto
bool property targetEquipmentHands auto
bool property targetEquipmentFeet auto
bool property targetEquipmentAmulet auto
bool property targetEquipmentRightHand auto
bool property targetEquipmentLeftHand auto

bool property enableVanillaDialogueAwareness auto ; Vanilla Dialogues: on or off. Kept under this name so saves keep their value
bool property vanillaDialogueNearbyOverhear auto ; Nearby NPCs Overhear: on by default
float property vanillaDialogueHearingDistance auto ; Hearing Distance, in meters
int property heardLinesMostWaiting auto ; Most lines the plugin keeps waiting for the next request. No MCM entry
bool property AllowForNPCtoFollow auto ;gia
;bool property followingNPCsit auto ;gia
;bool property followingNPCsleep auto ;gia
;bool property NPCstopandTalk auto ;gia
bool property NPCAnger auto ;gia
bool property NPCInventory auto
bool property NPCPackage auto Conditional
bool property NPCWalkOverOff auto ; NPCs Walk Over to Talk, stored the other way round: on by default, also in saves from before it
;bool property NPCForgive auto ;gia
bool property NPCDialogue auto ;gia

bool property NPCdebugSelectModeEnabled auto
; bool restartMantellaExe = False
int property HttpPort auto
int property eventTestRun auto ; Set to 1 from the console (setpqv MantellaQuest eventTestRun 1) to run the in-game test of the events. See MantellaEventTest
int property talkTestRun auto ; Set to 1 from the console (setpqv MantellaQuest talkTestRun 1) to run the in-game test of the talk settings. See MantellaTalkTest
int property actionTestRun auto ; Set to 1 from the console (setpqv MantellaQuest actionTestRun 1) to run the in-game test of the NPC actions, 2 to run it with Advanced Actions on, 3 and 4 for other mods' actions (4 with Advanced Actions on). See MantellaActionTest
int property heardLinesTestRun auto ; Set to 1 from the console (setpqv MantellaQuest heardLinesTestRun 1) to run the in-game test of Vanilla Dialogues. See MantellaHeardLinesTest
int property heardLinesTestOnLoad auto ; The run of that test to go on with when this save is loaded. Set in the saves the test makes

; The Conversation Wheel while it is open (see MantellaWheel)
bool _isWheelOpen = false
int _wheelPointedAt = 0 ; The place on the wheel pointed at now. It opens on place 0
int _wheelChoice = -1 ; The place that was picked. -1 for none yet
bool _wasWheelCancelled = false
int _wheelStartPlace = 0 ; Living World: the place the wheel opens on, and that option's text (SetWheelStart)
string _wheelStartText = ""
bool _isRingShown = false ; Living World: the ring that is open now has reached the screen
; Living World, Dual Input: one key to type and one to speak, in the same conversation. The microphone is off for Remake meanwhile,
; so the NPCs' turn ends with "Awaiting player input..." and nothing listens until the speak key is pressed
bool property dualInputEnabled auto
int property MantellaSpeakHotkey auto ; 0, the value in a save from before it, and -1 are no key
int property V_KEY = 47 autoReadonly
int property oid_dualInputEnabled auto ; Kept here, as MantellaMCM is Remake's own
int property oid_keymapSpeakHotkey auto
bool _hadSpeakHotkey = false ; V was offered once: after that the player's choice stays, also no key at all
bool _wasMicrophoneEnabled = false ; Given back when Dual Input is switched off
bool _isTypingLine = false ; The text key was pressed: its box is open or about to
bool _isStartingToSpeak = false
bool _isSpokenLineDue = false ; The speak key was pressed and the NPCs had said _linesBeforeSpeaking lines by then
int _linesBeforeSpeaking = 0
MantellaConversation _wheelEventScanConversation ; Set while the wheel is built when it shows Nearby and Random Event (SetWheelEventScan)
int property LEFT_MOUSE_BUTTON = 256 autoReadonly


event OnInit()
    assignDefaultSettings(0, true)
endEvent

; event OnUpdate()
;     If (restartMantellaExe)
;         restartMantellaExe = false
;         MantellaLauncher.LaunchMantellaExe()
;     EndIf
; endEvent

; lastVersion is the previous MCM version number defined in 'MantellaMCM.psc' before the new update is applied.
; Whenever a new repository value OR a new MCM setting is added, up the MCM version number returned by `ManatellaMCM.GetVersion()`
; and add the corresponding default value here in a block corresponding to the version number like the examples below
; Doing it like this will only assign the defaul values to settings that haven't been initialised prior.
function assignDefaultSettings(int lastVersion, bool isFirstInit = false)
    If (lastVersion < 25 || isFirstInit)
        ; Who Is Nearby starts as wide as joining was, so Shout finds the same people as before until the player changes it.
        ; Once only: an older block runs again from MantellaMCM.OnConfigOpen, and the player's choice is kept
        if shoutNearbyDistance == 0 ; Never 0 once set: its slider starts at 5
            if shoutHearingDistance > 0
                shoutNearbyDistance = shoutHearingDistance
            else ; A new game: Joining Distance gets its default further down
                shoutNearbyDistance = 20
            endIf
            ; Show Messages became Show Who Joins and Show Who Can Join: both start as it was
            showShoutCanJoinList = showShoutMessages
        endIf
    EndIf
    ; Version 24 added NPCs Walk Over to Talk (NPCWalkOverOff). Stored the other way round, so it needs no default here
    If (lastVersion < 23 || isFirstInit)
        vanillaDialogueNearbyOverhear = true
        vanillaDialogueHearingDistance = 20
        heardLinesMostWaiting = 500
    EndIf
    If (lastVersion < 22 || isFirstInit)
        MantellaShowHotkey = -1
    EndIf
    ; Version 21 added Show What Happened (npcEventHideText and the others). Stored the other way round, so it needs no default here
    If (lastVersion < 20 || isFirstInit)
        if !eventFollowerDefaultsAssigned ; Once only, so a later choice is kept even when an older block runs again (see MantellaMCM.OnConfigOpen)
            AssignEventFollowerDefaults()
        endIf
    EndIf
    ; Version 19 added People Who Must Answer a Group Line, and 17 Newcomers Remember. Both are Mantella's own settings now
    If (lastVersion < 18 || isFirstInit)
        shoutExcludeFollowers = false
        AssignEventDefaults()
    EndIf
    If (lastVersion < 16 || isFirstInit)
        shoutMaxListed = 30
    EndIf
    If (lastVersion < 15 || isFirstInit)
        showShoutMessages = false
        shoutHearingDistance = 20
        shoutMaxCandidates = 6
        shoutRequireLineOfSight = false
    EndIf
    If (lastVersion < 14 || isFirstInit)
        MantellaWheelHotkey = -1
    EndIf
    If (lastVersion < 13 || isFirstInit)
        eventRepeatCooldown = 10
    EndIf
    If (lastVersion < 12 || isFirstInit)
        npcEventEnabled = false
        npcEventFrequency = 20
        npcEventHearingDistance = 20
        npcEventRequireLineOfSight = false
        npcEventIncludeFollowers = true
        npcEventMaxCandidates = 6
        showNpcEventMessages = false
        MantellaNpcEventHotkey = -1
    EndIf
    If (lastVersion < 11 || isFirstInit)
        MantellaNpcInitiativeHotkey = -1
        npcInitiativeHotkeySkipsThreshold = false
        npcInitiativeIgnoreLineOfSight = false
    EndIf
    If (lastVersion < 10 || isFirstInit)
        npcInitiativeEnabled = false
        npcInitiativeOnLocationChange = true
        npcInitiativeIdleMinutes = 10
        npcInitiativeMinInterval = 60
        npcInitiativeSettleDelay = 3
        npcInitiativeMaxDistance = 10
        npcInitiativeMaxCandidates = 5
        npcInitiativeIncludeFollowers = true
        npcInitiativeMaxFollowers = 2
        showNpcInitiativeMessages = false
    EndIf
    ; Vanilla Dialogues starts off on a new game: players turn it on in the MCM or the Conversation Wheel
    ; (7 is the Mantella Vanilla Dialogue mod's version, which already set this. 8 is this add-on's previous release, which didn't)
    If (lastVersion < 7 || lastVersion == 8 || isFirstInit)
        enableVanillaDialogueAwareness = false
    EndIf
    If (lastVersion < 8 || isFirstInit)
        MantellaInterruptHotkey = -1
    EndIf
    If (lastVersion < 6 || isFirstInit)
        NPCInventory = false
    EndIf
    If (lastVersion < 5 || isFirstInit)
        showReminderMessages = true
    EndIf
    If (lastVersion < 4 || isFirstInit)
        playerTrackingOnTimeChange = true
        playerTrackingOnWeatherChange = true
    EndIf
    If (lastVersion < 3 || isFirstInit)
        worldID = 1
    EndIf
    If (lastVersion < 2 || isFirstInit)
        showRadiantDialogueMessages = true
    EndIf
    If (lastVersion < 1 || isFirstInit)
        microphoneEnabled = false ; Players type by default (H opens the typing box); they turn the microphone on in the MCM
        useHotkeyToStartMic = false
        MantellaEffectResponseTimer = 180

        MantellaStartHotkey = -1
        MantellaListenerTextHotkey = 35
        BindPromptHotkey(MantellaListenerTextHotkey)
        MantellaEndHotkey = -1
        MantellaCustomGameEventHotkey = -1
        MantellaRadiantHotkey = -1

        showDialogueItems = true

        radiantEnabled = false
        radiantDistance = 20
        radiantFrequency = 10


        playerCharacterDescription1 = ""
        playerCharacterDescription2 = ""
        playerCharacterUsePlayerDescription2 = false
        playerCharacterVoicePlayerInput = false
        playerCharacterVoiceModel = ""
        playerTrackingUsePCName = true

        
        playerTrackingOnItemAdded = true
        playerTrackingOnItemRemoved = true
        playerTrackingOnSpellCast = true
        playerTrackingOnHit = true
        playerTrackingOnLocationChange = true
        playerTrackingOnObjectEquipped = true
        playerTrackingOnObjectUnequipped = true
        playerTrackingOnPlayerBowShot = true
        playerTrackingOnSit = true
        playerTrackingOnGetUp = true

        playerEquipmentBody = true
        playerEquipmentHead = true
        playerEquipmentHands = true
        playerEquipmentFeet = true
        playerEquipmentAmulet = true
        playerEquipmentRightHand = true
        playerEquipmentLeftHand = true


        targetTrackingItemAdded = true
        targetTrackingItemRemoved = true
        targetTrackingOnSpellCast = true
        targetTrackingOnHit = true
        targetTrackingOnCombatStateChanged = true
        targetTrackingOnObjectEquipped = true
        targetTrackingOnObjectUnequipped = true
        targetTrackingOnSit = true
        targetTrackingOnGetUp = true
        targetTrackingAngerState = true

        targetEquipmentBody = true
        targetEquipmentHead = true
        targetEquipmentHands = true
        targetEquipmentFeet = true
        targetEquipmentAmulet = true
        targetEquipmentRightHand = true
        targetEquipmentLeftHand = true
        

	;followingNPCsit = false ;gia
	;followingNPCsleep = false ;gia
	;NPCstopandTalk = false ;gia
	AllowForNPCtoFollow = false ;gia
	NPCAnger = false ;gia
    NPCPackage = true
	;NPCForgive = false ;gia
	NPCDialogue = True ;gia
    
    NPCdebugSelectModeEnabled = false

        HttpPort = 4999
    EndIf
    ; Last, once every default is in place (Vanilla Dialogues itself is turned on in an older block). A new game can send the
    ; settings before these defaults exist, and would otherwise run with them until the next load
    SendHeardLinesSettings()
endFunction

; The Events page's defaults (MCM version 18)
Function AssignEventDefaults()
    npcEventAskForHint = false
    conversationEventAskForHint = false
    nearbyEventAskForHint = false
    nearbyEventMaxDescribed = 6
    nearbyEventIncludeFollowers = true
    randomEventAskForHint = false
    randomEventMaxDescribed = 6
    randomEventIncludeFollowers = true
    eventDefaultsAssigned = true
EndFunction

; Followers can be in every kind of event by default (MCM version 20). Until then they were left out by default
Function AssignEventFollowerDefaults()
    npcEventIncludeFollowers = true
    nearbyEventIncludeFollowers = true
    randomEventIncludeFollowers = true
    eventFollowerDefaultsAssigned = true
EndFunction

; Show What Happened on the Events page, for "npc", "conversation", "nearby" or "random"
bool Function ShowsEventText(string kind)
    if kind == "npc"
        return !npcEventHideText
    elseIf kind == "conversation"
        return !conversationEventHideText
    elseIf kind == "nearby"
        return !nearbyEventHideText
    elseIf kind == "random"
        return !randomEventHideText
    endIf
    return false
EndFunction

; SkyUI's version update does not run on every save. Called when the menu opens and before an event is generated
Function EnsureEventDefaults()
    if !eventDefaultsAssigned
        AssignEventDefaults()
    endIf
    if !eventFollowerDefaultsAssigned
        AssignEventFollowerDefaults()
    endIf
EndFunction

function BindStartAddHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the start hotkey KeyMapChange
    UnregisterForKey(MantellaStartHotkey)
    MantellaStartHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindPromptHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the prompt hotkey KeyMapChange
    UnregisterForKey(MantellaListenerTextHotkey)
    MantellaListenerTextHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindEndHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the end hotkey KeyMapChange
    UnregisterForKey(MantellaEndHotkey)
    MantellaEndHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindCustomGameEventHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the custom game event hotkey KeyMapChange
    UnregisterForKey(MantellaCustomGameEventHotkey)
    MantellaCustomGameEventHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindRadiantHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the prompt hotkey KeyMapChange
    UnregisterForKey(MantellaRadiantHotkey)
    MantellaRadiantHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindInterruptHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the interrupt hotkey KeyMapChange
    UnregisterForKey(MantellaInterruptHotkey)
    MantellaInterruptHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindNpcInitiativeHotkey(int keyCode)
    ;used by the MCM_GeneralSettings KeyMapChange (from the NPC Initiative page) when updating the NPC Initiative hotkey
    UnregisterForKey(MantellaNpcInitiativeHotkey)
    MantellaNpcInitiativeHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindNpcEventHotkey(int keyCode)
    ;used by the MCM_GeneralSettings KeyMapChange (from the NPC Events page) when updating the NPC Event hotkey
    UnregisterForKey(MantellaNpcEventHotkey)
    MantellaNpcEventHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindShowHotkey(int keyCode)
    UnregisterForKey(MantellaShowHotkey)
    MantellaShowHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endFunction

function BindWheelHotkey(int keyCode)
    ;used by the MCM_GeneralSettings when updating the Conversation Wheel hotkey KeyMapChange
    UnregisterForKey(MantellaWheelHotkey)
    MantellaWheelHotkey=keyCode
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endfunction

function BindSpeakHotkey(int keyCode)
    UnregisterForKey(MantellaSpeakHotkey)
    MantellaSpeakHotkey = keyCode
    _hadSpeakHotkey = true
    RegisterHotkeys() ; Also brings back a key another hotkey shares. An unmapped key (-1) isn't registered
endFunction

; Called on every game load (from MantellaListenerScript). A key registration can get lost while the key stays set in the MCM,
; and then the hotkey does nothing until it is rebound
function RegisterHotkeys()
    RegisterHotkey(MantellaStartHotkey)
    RegisterHotkey(MantellaListenerTextHotkey)
    RegisterHotkey(MantellaEndHotkey)
    RegisterHotkey(MantellaCustomGameEventHotkey)
    RegisterHotkey(MantellaRadiantHotkey)
    RegisterHotkey(MantellaInterruptHotkey)
    RegisterHotkey(MantellaNpcInitiativeHotkey)
    RegisterHotkey(MantellaNpcEventHotkey)
    RegisterHotkey(MantellaWheelHotkey)
    RegisterHotkey(MantellaShowHotkey)
    RegisterHotkey(MantellaSpeakHotkey)
endfunction

function RegisterHotkey(int keyCode)
    if keyCode > 0 ; -1 is unbound
        RegisterForKey(keyCode)
    endIf
endfunction

bool Function IsVR()
    return Debug.GetVersionNumber() == "1.4.15.0"
EndFunction

; True when the Vanilla Dialogues SKSE plugin (MantellaHeardLines.dll) is loaded
bool Function IsHeardLinesInstalled()
    return SKSE.GetPluginVersion("MantellaHeardLines") >= 0
EndFunction

; True when the old Mantella Vanilla Dialogue mod's plugin (MantellaDialogue.dll) is still loaded
bool Function IsOldVanillaDialogueInstalled()
    return SKSE.GetPluginVersion("MantellaDialogue") >= 0
EndFunction

; Turns Vanilla Dialogues on or off and tells the plugin
Function SetVanillaDialogues(bool on)
    enableVanillaDialogueAwareness = on
    SendHeardLinesSettings()
EndFunction

; Hands the plugin its settings. Needed on every game load and new game, as it catches nothing until it has them
Function SendHeardLinesSettings()
    if !IsHeardLinesInstalled()
        return
    endIf
    ; SkyUI's version update does not run on every save, so a missing value is filled in here, as EnsureEventDefaults does
    if vanillaDialogueHearingDistance <= 0 ; The version 23 defaults never arrived, so Nearby NPCs Overhear wasn't set either
        vanillaDialogueHearingDistance = 20
        vanillaDialogueNearbyOverhear = true
    endIf
    ; 200 was the default before 500, and no MCM entry sets it, so a save still holding 200 moves up
    if heardLinesMostWaiting <= 0 || heardLinesMostWaiting == 200
        heardLinesMostWaiting = 500
    endIf
    MantellaHeardLines.SetSettings(enableVanillaDialogueAwareness, vanillaDialogueNearbyOverhear, vanillaDialogueHearingDistance * MantellaShout.METER_UNITS(), heardLinesMostWaiting)
EndFunction

; True when the quest tag check plugin (MantellaQuestChecks.dll) is loaded
bool Function IsQuestChecksInstalled()
    return SKSE.GetPluginVersion("MantellaQuestChecks") >= 0
EndFunction

bool Function IsVoiceClipsInstalled()
    return SKSE.GetPluginVersion("MantellaVoiceClips") >= 0
EndFunction

; Hands a check list from MantellaSoftware (a nested dictionary of the reply) to the quest tag check plugin
bool Function SetQuestCheckList(int listHandle, MantellaConstants consts)
    if !listHandle || !IsQuestChecksInstalled()
        return false
    endIf
    string version = SKSE_HTTP.getString(listHandle, consts.KEY_QUESTCHECKS_VERSION, "")
    string[] functions = SKSE_HTTP.getStringArray(listHandle, consts.KEY_QUESTCHECKS_FUNCTIONS)
    string[] references = SKSE_HTTP.getStringArray(listHandle, consts.KEY_QUESTCHECKS_REFERENCES)
    string[] params1 = SKSE_HTTP.getStringArray(listHandle, consts.KEY_QUESTCHECKS_PARAMS1)
    string[] params2 = SKSE_HTTP.getStringArray(listHandle, consts.KEY_QUESTCHECKS_PARAMS2)
    return MantellaQuestChecks.SetCheckList(version, functions, references, params1, params2)
EndFunction

bool function restartMantellaExe()
    ; restartMantellaExe = true
    ; RegisterForSingleUpdate(1)
    MantellaLauncher.LaunchMantellaExe() 
    ;Note: If you need to debug this call to the SKSE plugin, you need to call it from the commented out single update above instead
    ;      or the VS debugger will crash (due to being called from the MCM thread?).
    ;      Check the corresponding commented out OnUpdate at the beginning of the script.
EndFunction

; The wheel shows while the hotkey is held. Point at an option and click (or press Activate) to pick it.
; Letting go of the hotkey closes it, and nothing happens unless an option was picked
Function OpenWheel()
    if _isWheelOpen
        return
    endIf
    _isWheelOpen = true
    _wheelPointedAt = 0
    _wheelChoice = -1
    _wasWheelCancelled = false
    _isRingShown = false
    _wheelEventScanConversation = None
    ; Left registered after the wheel closes: unregistering here could stop the next wheel, which may already be open by then.
    ; Every handler checks _isWheelOpen
    RegisterForModEvent("UIWheelMenu_SetOption", "OnWheelPointedAt")
    RegisterForModEvent("UIWheelMenu_ChooseOption", "OnWheelChoice")
    RegisterForModEvent("UIWheelMenu_CloseMenu", "OnWheelClosed")
    RegisterForModEvent("UIWheelMenu_LoadMenu", "OnWheelShown")
    RegisterForKey(LEFT_MOUSE_BUTTON) ; The wheel itself only picks with Activate (E / Enter), not with a click
    MantellaWheel.Open(self) ; Calls WheelFinished. Not called again here: by then the next wheel may be open
EndFunction

; Called by MantellaWheel as soon as the wheel has closed, before the chosen option runs. Some options take a few seconds
; (starting a conversation), and the wheel can open again right away instead of after them
Function WheelFinished()
    if !_isWheelOpen
        return
    endIf
    if !IsMantellaHotkey(LEFT_MOUSE_BUTTON)
        UnregisterForKey(LEFT_MOUSE_BUTTON)
    endIf
    _isWheelOpen = false
EndFunction

; Living World: the place the wheel opens on and the text of the option there. Set before it opens, as the wheel itself
; only reports the places pointed at afterwards
Function SetWheelStart(int place, string text)
    _wheelStartPlace = place
    _wheelStartText = text
    _wheelPointedAt = place
EndFunction

; Living World: an option that opens a second ring was picked. Waits until the first ring is off the screen and forgets its
; choice, so the second can open. False when the hotkey was let go meanwhile: then nothing more opens
bool Function NextWheelRing()
    int waited = 0
    while UI.IsMenuOpen("CustomMenu") && waited < 20
        Utility.WaitMenuMode(0.05)
        waited += 1
    endWhile
    if !WheelStaysOpen() && !Input.IsKeyPressed(MantellaWheelHotkey)
        return false
    endIf
    _isRingShown = false
    _wheelChoice = -1
    _wasWheelCancelled = false
    return true
EndFunction

; On VR with the hotkey on a controller button, the wheel stays open after the button is let go: pressing it again closes it.
; A VR player reported that the wheel closed at once while the controller button was still held (a keyboard key worked). Most
; likely Input.IsKeyPressed can't see VR controller buttons, or the game reports the button let go when the menu opens. Not
; checked against SKSE VR's source, which isn't published. Keyboard keys are below 256, VR controller buttons above
bool Function WheelStaysOpen()
    return IsVR() && MantellaWheelHotkey >= 256
EndFunction

bool Function IsMantellaHotkey(int keyCode)
    if keyCode == MantellaSpeakHotkey ; Living World
        return true
    endIf
    return keyCode == MantellaStartHotkey || keyCode == MantellaListenerTextHotkey || keyCode == MantellaEndHotkey || keyCode == MantellaCustomGameEventHotkey || keyCode == MantellaRadiantHotkey || keyCode == MantellaInterruptHotkey || keyCode == MantellaNpcInitiativeHotkey || keyCode == MantellaNpcEventHotkey || keyCode == MantellaWheelHotkey || keyCode == MantellaShowHotkey
EndFunction

; The hotkey may have been let go before the wheel was on screen, when OnKeyUp could not close it yet
Event OnWheelShown(string eventName, string strArg, float numArg, Form sender)
    if !_isWheelOpen
        return
    endIf
    _isRingShown = true
    if _wasWheelCancelled || (_wheelChoice < 0 && !WheelStaysOpen() && !Input.IsKeyPressed(MantellaWheelHotkey))
        CloseWheel()
        return
    endIf
    FitWheelTexts()
    ; After the texts: on another thread, who is nearby, in case Nearby or Random Event is picked. Started here, not while the
    ; wheel is built, as its checks took frames before the wheel showed
    MantellaConversation conversation = _wheelEventScanConversation
    _wheelEventScanConversation = None
    if conversation && _isWheelOpen && !_wasWheelCancelled
        conversation.StartEventScan()
    endIf
EndEvent

; The wheel shows Nearby and Random Event: the search for who is nearby starts once it is on screen (OnWheelShown)
Function SetWheelEventScan(MantellaConversation conversation)
    _wheelEventScanConversation = conversation
EndFunction

; UIWheelMenu's text fields are small and cut off what doesn't fit: the labels on the wheel, the text below it and the name above it.
; They shrink it to fit instead, as UIExtensions' own follower wheel does for names. Then the texts are set again, so they are laid out
; with it (UIWheelMenu sets them on this same event, maybe before this ran)
Function FitWheelTexts()
    string root = "_root.WheelPhase.WheelBase."
    string[] fields = new string[10]
    fields[0] = "TextLeft00"
    fields[1] = "TextLeft01"
    fields[2] = "TextLeft02"
    fields[3] = "TextLeft03"
    fields[4] = "TextRight00"
    fields[5] = "TextRight01"
    fields[6] = "TextRight02"
    fields[7] = "TextRight03"
    fields[8] = "Option"
    fields[9] = "Name"
    int i = 0
    while i < fields.Length
        UI.SetString("CustomMenu", root + fields[i] + ".textAutoSize", "shrink")
        i += 1
    endWhile
    MLWR_WheelText.MoveToMiddle()
    UIWheelMenu wheel = UIExtensions.GetMenu("UIWheelMenu", false) as UIWheelMenu
    if wheel && _isWheelOpen
        wheel.UpdateWheelOptionLabels()
        wheel.UpdateWheelOptions()
        wheel.UpdateWheelSelection() ; Shows the pointed-at option's text again
        wheel.UpdateWheelTextColors() ; Living World: greyed options stay grey after their labels were set again
        if _wheelPointedAt == _wheelStartPlace ; UpdateWheelSelection does nothing for the place already pointed at
            MLWR_WheelText.Show(_wheelStartText)
        endIf
    endIf
EndFunction

Event OnWheelPointedAt(string eventName, string strArg, float numArg, Form sender)
    _wheelPointedAt = numArg as int
EndEvent

; Picked with Activate (E / Enter)
Event OnWheelChoice(string eventName, string strArg, float numArg, Form sender)
    if _wheelChoice < 0
        _wheelChoice = numArg as int
    endIf
EndEvent

; Closes the wheel from here: on a click, or when the hotkey is let go. Nothing is picked unless _wheelChoice is set
Function CloseWheel()
    if _wheelChoice < 0
        _wasWheelCancelled = true
    endIf
    UI.CloseCustomMenu()
    EndWheelWait()
EndFunction

; UIWheelMenu waits for its own choice event, which a click or letting go of the hotkey never sends, so its wait is ended
; here. Otherwise it would only return 5 seconds later, and the wheel couldn't open again until then. Its wait only ends
; once the wheel is off the screen. A choice event can't end it: UIWheelMenu stops listening for choices when it closes
Function EndWheelWait()
    UIExtensions.GetMenu("UIWheelMenu", false).Unlock()
EndFunction

; Closed by the wheel itself: picked with Activate, or closed with Escape / Tab
Event OnWheelClosed(string eventName, string strArg, float numArg, Form sender)
    if !IsThisRingClosed()
        return
    endIf
    if _isWheelOpen
        if _wheelChoice < 0
            _wasWheelCancelled = true
        endIf
        EndWheelWait()
    endIf
EndEvent

; Living World: false when the closing that was reported is the first ring's and the second is open or on its way. With many
; scripts running the report can come that late, and it would close the second ring at once
bool Function IsThisRingClosed()
    int waited = 0
    while _isRingShown && UI.IsMenuOpen("CustomMenu") && waited < 10 ; A ring that is closing now is off the screen in a moment
        Utility.WaitMenuMode(0.05)
        waited += 1
    endWhile
    return _isRingShown && !UI.IsMenuOpen("CustomMenu")
EndFunction

; The place that was picked, or -1 if the wheel was closed without a choice
int Function GetWheelChoice()
    return _wheelChoice
EndFunction

; True when the wheel was closed without a choice. What UIWheelMenu returned then is an old choice
bool Function WasWheelCancelled()
    return _wasWheelCancelled
EndFunction

; Not limited to outside menus like OnKeyDown: the wheel is a menu
Event OnKeyUp(int KeyCode, float HoldTime)
    if !_isWheelOpen || _wasWheelCancelled
        return
    endIf
    if KeyCode == MantellaWheelHotkey
        if WheelStaysOpen()
            return ; Closed by pressing the button again (OnKeyDown), picking an option or the menu's own back button
        endIf
        CloseWheel() ; Let go without a choice, or after picking with Activate in case the wheel didn't close itself
    elseIf _wheelChoice >= 0
        return
    elseIf KeyCode == LEFT_MOUSE_BUTTON && UI.IsMenuOpen("CustomMenu")
        _wheelChoice = _wheelPointedAt
        CloseWheel()
    endIf
EndEvent

Event OnKeyDown(int KeyCode)
    ; Before the menu check below: the wheel is a menu
    if KeyCode == MantellaWheelHotkey && _isWheelOpen && WheelStaysOpen()
        if !_wasWheelCancelled
            CloseWheel() ; Keeps a choice made with Activate, in case the wheel didn't close itself
        endIf
        return
    endIf
    ;this function was previously in MantellaListener Script back in Mantella 0.9.2
	;this ensures the right key is pressed and only activated while not in menu mode
    if !utility.IsInMenuMode()
        if KeyCode == MantellaStartHotkey
            Actor targetRef = (Game.GetCurrentCrosshairRef() as actor)            
            if (targetRef) ;If we have a target under the crosshair, cast sepll on it
                MantellaSpell.cast(PlayerRef, targetRef)
                ;Utility.Wait(0.5)
            endIf        
        elseIf KeyCode == MantellaListenerTextHotkey
            MantellaConversation roomConversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
            If (!roomConversation.IsRunning())
                MantellaShout.SayToRoom(self, roomConversation) ; Just saying something: said to whoever is around
            ElseIf dualInputEnabled
                TypeLine(roomConversation)
            ElseIf(!microphoneEnabled) ;Otherwise, try to open player text input if microphone is off
                MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
                if(conversation.IsRunning())
                    conversation.GetPlayerTextInput()
                endIf
            elseIf (useHotkeyToStartMic)
                MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
                if(conversation.IsRunning())
                    conversation.sendRequestForVoiceTranscribe()
                endIf
            endIf
        elseIf KeyCode == MantellaSpeakHotkey && dualInputEnabled
            SpeakLine(Quest.GetQuest("MantellaConversation") as MantellaConversation)
        elseIf KeyCode == MantellaEndHotkey
            Actor targetRef = (Game.GetCurrentCrosshairRef() as actor)            
            if (targetRef) ;If we have a target under the crosshair, cast sepll on it
                MantellaRemoveNpcSpell.cast(PlayerRef, targetRef)
            else
                MantellaEndSpell.cast(PlayerRef)
            endIf
        elseIf KeyCode == MantellaCustomGameEventHotkey
            MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
            if(conversation.IsRunning())
                UIExtensions.InitMenu("UITextEntryMenu")
                UIExtensions.OpenMenu("UITextEntryMenu")
                string gameEventEntry = UIExtensions.GetMenuResultString("UITextEntryMenu")
                if (gameEventEntry && gameEventEntry != "")
                    gameEventEntry = gameEventEntry+"\n"
                    conversation.AddIngameEvent(gameEventEntry)
                endIf
            endIf
        elseIf KeyCode == MantellaInterruptHotkey
            MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
            if(conversation.IsRunning())
                conversation.RequestInterrupt()
            endIf
        elseIf KeyCode == MantellaNpcInitiativeHotkey
            SendModEvent("Mantella_NpcInitiativeHotkey") ; The check lives in MantellaListenerScript
        elseIf KeyCode == MantellaNpcEventHotkey
            SendModEvent("Mantella_NpcEventHotkey") ; The check lives in MantellaListenerScript
        elseIf KeyCode == MantellaWheelHotkey
            OpenWheel()
        elseIf KeyCode == MantellaShowHotkey
            MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
            conversation.RequestShow()
        elseIf KeyCode == MantellaRadiantHotkey
            radiantEnabled =! radiantEnabled
            if radiantEnabled == True
                Debug.Notification("Radiant Dialogue enabled. It is deprecated: try NPC Event instead.")
            else
                Debug.Notification("Radiant Dialogue disabled.")
            endIf
        endIf
    endIf
endEvent

; Living World: switches Dual Input. Works in the middle of a conversation, also while the microphone listens
Function SetDualInput(bool on)
    if on == dualInputEnabled
        return
    endIf
    MantellaConversation conversation = Quest.GetQuest("MantellaConversation") as MantellaConversation
    dualInputEnabled = on
    _isTypingLine = false ; Switching it off and on frees a key that a lost script left busy
    _isStartingToSpeak = false
    if on
        _wasMicrophoneEnabled = microphoneEnabled
        microphoneEnabled = false
        if !_hadSpeakHotkey && !IsMantellaHotkey(V_KEY)
            BindSpeakHotkey(V_KEY)
        endIf
        ; The microphone may be listening now: the text key ends that, as after the speak key
        _isSpokenLineDue = _wasMicrophoneEnabled && conversation.IsRunning()
        _linesBeforeSpeaking = conversation.NpcLinesReceived()
        return
    endIf
    microphoneEnabled = _wasMicrophoneEnabled
    _isSpokenLineDue = false
    if microphoneEnabled && !useHotkeyToStartMic && conversation.IsRunning() && conversation.IsPlayersTurn()
        conversation.sendRequestForVoiceTranscribe() ; Otherwise nothing would listen in this turn
    endIf
EndFunction

; Dual Input, the text key during a conversation. Opens the box in the player's turn, also when the speak key listens and nothing was said yet
Function TypeLine(MantellaConversation conversation)
    if _isTypingLine
        return
    endIf
    _isTypingLine = true
    if _isSpokenLineDue
        StopListening(conversation)
        _isSpokenLineDue = false
    endIf
    int linesBefore = conversation.NpcLinesReceived()
    UIExtensions.InitMenu("UITextEntryMenu") ; Forgets an older line, so what is read below was typed now
    conversation.GetPlayerTextInput()
    string line = UIExtensions.GetMenuResultString("UITextEntryMenu")
    if line != "" && (!conversation.IsRunning() || conversation.IsEnding())
        Debug.Notification("Your line wasn't sent: the conversation has ended")
    elseIf line != "" && conversation.NpcLinesReceived() != linesBefore
        Debug.Notification("Your line wasn't sent: someone else spoke first. Type it again")
    endIf
    _isTypingLine = false
EndFunction

; The speak key listens, or its line is being answered. Asks Mantella to stop listening and waits until the turn is back.
; If something was said already, that line counts and the NPCs answer it
Function StopListening(MantellaConversation conversation)
    int looks = 0
    while looks < 200 && conversation.IsRunning() && !conversation.IsPlayersTurn() && conversation.NpcLinesReceived() == _linesBeforeSpeaking
        if looks % 20 == 0 ; Again every second: Mantella may not have begun to listen
            int handle = SKSE_HTTP.createDictionary()
            SKSE_HTTP.setString(handle, conversation.mConsts.KEY_REQUESTTYPE, conversation.mConsts.KEY_REQUESTTYPE_INTERRUPT)
            SKSE_HTTP.setBool(handle, "mlwr_type_instead", true)
            SKSE_HTTP.sendLocalhostHttpRequest(handle, HttpPort, conversation.mConsts.HTTP_ROUTE_MAIN)
        endIf
        Utility.Wait(0.05)
        looks += 1
    endWhile
EndFunction

; Dual Input, the speak key: listens for one line. With nobody talking it is said to whoever is around
Function SpeakLine(MantellaConversation conversation)
    if _isTypingLine || _isStartingToSpeak
        return
    endIf
    _isStartingToSpeak = true
    if !conversation.IsRunning()
        SpeakToRoom(conversation)
    elseIf WaitForFirstTurn(conversation)
        _linesBeforeSpeaking = conversation.NpcLinesReceived()
        if !_isTypingLine ; The text key came first
            _isSpokenLineDue = true
            conversation.sendRequestForVoiceTranscribe()
        endIf
    endIf
    _isStartingToSpeak = false
EndFunction

; True in the player's turn. While a conversation starts, waits for that turn instead of listening early: Mantella can't tell then whether
; Dual Input is on. Not while the NPCs talk: the microphone must not hear them
bool Function WaitForFirstTurn(MantellaConversation conversation)
    int looks = 0
    while !conversation.IsPlayersTurn()
        if looks >= 300 || _isTypingLine || !conversation.IsRunning() || conversation.IsEnding() || conversation.NpcLinesReceived() > 0 || !conversation.IsPlayerInConversation()
            return false
        endIf
        if looks == 10
            Debug.Notification("Wait a moment before you speak...")
        endIf
        Utility.Wait(0.05)
        looks += 1
    endWhile
    return !_isTypingLine
EndFunction

; As MantellaShout.SayToRoom with the microphone, which is off for Remake while Dual Input is on
Function SpeakToRoom(MantellaConversation conversation)
    if !conversation.BeginSayToRoom()
        return
    endIf
    Debug.Notification("Getting ready...")
    if !conversation.IsRunning()
        Actor[] nobody ; Looked for while the player speaks
        Form[] noForms
        int[] noHandles
        Actor[] actors = new Actor[1]
        actors[0] = PlayerRef
        conversation.Start()
        conversation.SetRoomStart("", nobody, noForms, noHandles, 0)
        conversation.StartConversation(actors) ; Listens by itself once the conversation is ready
        _linesBeforeSpeaking = 0
        _isSpokenLineDue = true
    endIf
    conversation.EndSayToRoom()
EndFunction
