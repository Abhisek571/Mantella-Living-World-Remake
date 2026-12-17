Scriptname {MODULE}_Talk Hidden
{Who is in Mantella's running conversation. Apart from the Common helpers, because it names a Mantella script. Edit only
Shared/Scripts/Talk.psc: the build writes each module's copy.}

MantellaConversation Function Conversation() global
	Return Game.GetFormFromFile(0x03D41A, "Mantella.esp") as MantellaConversation
EndFunction

; A talk runs and the player is in it (not a radiant talk between NPCs).
bool Function PlayerInTalk() global
	MantellaConversation talk = Conversation()
	Return talk && talk.IsRunning() && talk.IsPlayerInConversation()
EndFunction

bool Function InTalk(Actor akActor) global
	MantellaConversation talk = Conversation()
	If !akActor || !talk || !talk.IsRunning()
		Return false
	EndIf
	int i = talk.CountActorsInConversation()
	While i > 0
		i -= 1
		If talk.GetActorInConversationByIndex(i) == akActor
			Return true
		EndIf
	EndWhile
	Return false
EndFunction

; A child is in the conversation: nothing intimate is told, asked or started. Also true while the talk is ending.
bool Function MinorInTalk() global
	MantellaConversation talk = Conversation()
	If !talk
		Return false
	EndIf
	int i = talk.CountActorsInConversation()
	While i > 0
		i -= 1
		If {MODULE}_Common.IsMinor(talk.GetActorInConversationByIndex(i))
			Return true
		EndIf
	EndWhile
	Return false
EndFunction
