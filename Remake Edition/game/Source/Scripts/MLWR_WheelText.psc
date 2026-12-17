Scriptname MLWR_WheelText Hidden
{The Conversation Wheel's text about the option pointed at, moved into the circle in the middle. UIWheelMenu shows it below the
wheel and has no property for its place, but its text field can be moved while the menu is open. The numbers are from UIExtensions'
wheelmenu.swf (Vel'dun's version has the same layout): the wheel is 500 by 500, the circle in its middle has a radius of 50.}

string Function MENU() global
	Return "CustomMenu"
EndFunction

string Function ROOT() global
	Return "_root.WheelPhase.WheelBase."
EndFunction

; Once per ring, when it is on screen. MantellaRepository.FitWheelTexts makes the text shrink to fit.
Function MoveToMiddle() global
	float middle = 250.0
	float scale = 0.8
	float halfWidth = 54.5  ; from the field's own zero point to its middle, at full size
	float halfHeight = 27.0
	string field = ROOT() + "Option."
	UI.SetBool(MENU(), ROOT() + "Knot._visible", false)  ; the pointer drawn where the text goes
	UI.SetFloat(MENU(), field + "_xscale", scale * 100.0)
	UI.SetFloat(MENU(), field + "_yscale", scale * 100.0)
	UI.SetFloat(MENU(), field + "_x", middle - halfWidth * scale)
	UI.SetFloat(MENU(), field + "_y", middle - halfHeight * scale)
	UI.SetString(MENU(), field + "verticalAlign", "center")
EndFunction

Function Show(string asText) global
	UI.SetString(MENU(), ROOT() + "Option.text", asText)
EndFunction
