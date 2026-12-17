Scriptname MLWR_Ask Hidden
{Brings something up in a Mantella Remake talk: the talk with that person starts or goes on, the NPCs are told in one neutral
in-game event what the player wants, and they answer in character. What comes of it is up to them and the actions they have.}

Function Ask(MantellaRepository akRepository, MantellaConversation akTalk, Actor akTarget, string asEvent) global
	If BringIn(akTalk, akTarget)
		Happens(akRepository, akTalk, asEvent)
	EndIf
EndFunction

; Starts the talk with akTarget, or adds them to the one the player is in. False, with the reason on screen, when they cannot
; talk now.
bool Function BringIn(MantellaConversation akTalk, Actor akTarget) global
	bool isRunning = akTalk.IsRunning()
	If isRunning && !akTalk.IsPlayerInConversation()
		Debug.Notification("Join the talk first")
		Return false
	ElseIf isRunning && akTalk.Participants.HasForm(akTarget)
		Return true
	EndIf
	string reason = MantellaActorChecks.UnavailableReason(akTarget, isRunning)
	If reason != ""
		Debug.Notification(akTarget.GetDisplayName() + " can't talk now: " + reason)
		Return false
	EndIf
	If isRunning
		Actor[] added = new Actor[1]
		added[0] = akTarget
		akTalk.AddActorsToConversation(added)
		Return true
	EndIf
	Actor[] people = new Actor[2]
	people[0] = Game.GetPlayer()
	people[1] = akTarget
	Debug.Notification("Starting conversation...")
	akTalk.Start()
	akTalk.StartConversation(people)
	Return true
EndFunction

; The NPCs are told asEvent and answer it. In the player's turn it is sent at once with ".", Mantella Remake's way to let the
; NPCs go on without the player saying anything. With an open microphone there is no such moment: it goes with the next line.
Function Happens(MantellaRepository akRepository, MantellaConversation akTalk, string asEvent) global
	bool listens = akRepository.microphoneEnabled && !akRepository.useHotkeyToStartMic
	bool isTurn = !listens && WaitForTurn(akTalk)
	If !akTalk.IsRunning()
		Return
	EndIf
	akTalk.AddIngameEvent(asEvent)
	If isTurn
		akTalk.SayAsPlayer(".")
	EndIf
EndFunction

; True once it is the player's turn and nobody speaks; false when that took too long or the talk ended.
bool Function WaitForTurn(MantellaConversation akTalk) global
	int tries = 60  ; half a second each
	While tries > 0 && akTalk.IsRunning()
		If akTalk.IsPlayersTurn() && !akTalk.GetIsTalking()
			Return true
		EndIf
		Utility.Wait(0.5)
		tries -= 1
	EndWhile
	Return false
EndFunction
