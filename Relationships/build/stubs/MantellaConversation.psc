Scriptname MantellaConversation extends Quest hidden
; Compile stub: only what the bridge calls.
bool Function GetIsTalking()
EndFunction
Function AddExtraRequestAction(string extraAction)
EndFunction
function RequestContinueConversation(bool updateInGameEvents = false)
endFunction
int Function CountActorsInConversation()
EndFunction
Actor Function GetActorInConversationByIndex(int indexOfActor)
EndFunction
bool Function IsPlayerInConversation()
EndFunction

Actor function GetActorByName(string actorName)
EndFunction
Function RemoveActorsFromConversation(Actor[] actorsToRemove)
EndFunction
Function AddIngameEvent(string eventText)
EndFunction
Function AddActorsToConversation(Actor[] actorsToAdd)
EndFunction
Function AddTeammatesInEarshot()
EndFunction
Function EndConversation()
EndFunction
