Scriptname UIMenuBase extends Quest
{Compile only: the functions of UIExtensions that Mantella Remake and the wheel call. The real script is used in the game.}

Function Unlock()
EndFunction

int Function OpenMenu(Form akForm = None, Form akReceiver = None)
	Return 0
EndFunction

int Function GetResultInt()
	Return 0
EndFunction

string Function GetResultString()
	Return ""
EndFunction

Function SetPropertyString(string propertyName, string value)
EndFunction

Function SetPropertyInt(string propertyName, int value)
EndFunction

Function SetPropertyIndexInt(string propertyName, int index, int value)
EndFunction

Function SetPropertyIndexBool(string propertyName, int index, bool value)
EndFunction

Function SetPropertyIndexString(string propertyName, int index, string value)
EndFunction
