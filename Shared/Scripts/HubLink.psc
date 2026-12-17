Scriptname {MODULE}_HubLink Hidden
{The way to the Integration Hub's main script, for the modules that use it. Apart from the Common helpers, because it names
a Hub script. Edit only Shared/Scripts/HubLink.psc: the build writes each module's copy.}

; The Integration Hub, or None when it is not installed.
MLW_Hub Function Hub() global
	If !{MODULE}_Common.HubLoaded()
		Return None
	EndIf
	Return Game.GetFormFromFile(0x000820, "Mantella Living World - Integration Hub.esp") as MLW_Hub
EndFunction

; One line in the Hub's debug log. asModule: whose line it is.
Function Log(string asModule, string asText) global
	MLW_Hub found = Hub()
	If found
		found.Log(asModule, asText)
	EndIf
EndFunction
