Scriptname MantellaConversation extends Quest hidden
; Compile stub: only what this mod calls.
Actor function GetActorByName(string actorName)
EndFunction
int Function CountActorsInConversation()
EndFunction
Actor Function GetActorInConversationByIndex(int indexOfActor)
EndFunction
Function StartConversation(Actor[] actorsToStartConversationWith)
EndFunction
Function EndConversation()
EndFunction
bool Function IsPlayerInConversation()
EndFunction
Function TriggerApproachMoveAction(Actor approachingActor)
EndFunction
Function RemoveActorsFromConversation(Actor[] actorsToRemove)
EndFunction
bool Function GetIsTalking()
EndFunction
Function AddIngameEvent(string eventText)
EndFunction
Function AddExtraRequestAction(string extraAction)
EndFunction
Function RequestContinueConversation(bool updateInGameEvents = false)
EndFunction
Function AddActorsToConversation(Actor[] actorsToAdd)
EndFunction
Function AddTeammatesInEarshot()
EndFunction
