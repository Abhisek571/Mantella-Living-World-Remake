Scriptname MLWR_Modules Hidden
{Which optional parts are installed, for the Conversation Wheel: each function returns what has to be installed first, "" when
nothing. Names no script of those parts, so it works when they are missing.}

bool Function IsLoaded(string asPlugin) global
	Return Game.GetModByName(asPlugin) != 255 || Game.GetLightModByName(asPlugin) != 65535
EndFunction

string Function MissingForParty() global
	If !IsLoaded("Mantella Living World - Followers.esp")
		Return "Needs the Followers module"
	ElseIf !IsLoaded("nwsFollowerFramework.esp")
		Return "Needs Nether's Follower Framework"
	EndIf
	Return ""
EndFunction

string Function MissingForWorld() global
	If !IsLoaded("Mantella Living World - World.esp")
		Return "Needs the World module"
	EndIf
	Return ""
EndFunction

string Function MissingForHub() global
	If !IsLoaded("Mantella Living World - Integration Hub.esp")
		Return "Needs the Integration Hub"
	EndIf
	Return ""
EndFunction
