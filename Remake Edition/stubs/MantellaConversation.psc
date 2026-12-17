Scriptname MantellaConversation extends Quest
{Compile only: the functions Living World calls, with the parameters Mantella Remake 1.2 gives them. Papyrus fills in
default values when the caller is compiled, so scripts built for the original Mantella pass too few to Remake.
Remake has no AddTeammatesInEarshot and no TriggerApproachMoveAction: only parts this edition keeps off call them.}

Function AddActorsToConversation(Actor[] actorsToAdd)
EndFunction

Function AddExtraRequestAction(string extraAction)
EndFunction

Function AddIngameEvent(string eventText)
EndFunction

Function AddTeammatesInEarshot()
EndFunction

int Function CountActorsInConversation()
	Return 0
EndFunction

Function EndConversation(bool sendEndTime = true)
EndFunction

Actor Function GetActorByName(string actorName)
	Return None
EndFunction

Actor Function GetActorInConversation(string actorName)
	Return None
EndFunction

Actor Function GetActorInConversationByIndex(int indexOfActor)
	Return None
EndFunction

bool Function GetIsTalking()
	Return false
EndFunction

bool Function IsPlayerInConversation()
	Return false
EndFunction

Function RemoveActorsFromConversation(Actor[] actorsToRemove)
EndFunction

Function RequestContinueConversation(bool updateInGameEvents = false, bool buildNewNearby = true)
EndFunction

Function sendRequestForPlayerInput(string playerInput, bool updateContext)
EndFunction

Function StartConversation(Actor[] actorsToStartConversationWith)
EndFunction

Function TriggerApproachMoveAction(Actor approachingActor)
EndFunction
