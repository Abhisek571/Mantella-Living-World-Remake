Scriptname MLWR_WheelWorld Hidden
{The Conversation Wheel's options that need the World module. The module is optional: ask
MLWR_Modules.MissingForWorld() first.}

; Opens what this person keeps for the player. World shows the result on screen and tells the NPCs.
Function KeepSafe(Actor akActor) global
	MLWW_Services services = Game.GetFormFromFile(0x00080B, "Mantella Living World - World.esp") as MLWW_Services
	If services
		services.KeepSafe(akActor)
	EndIf
EndFunction
