Scriptname MRB_Text Hidden
{Shared wording helpers for the bridge scripts.}

; A JSON string literal: quotes and backslashes escaped, for raw JSON written with JsonUtil.SetRawPathValue.
string Function Quote(string asText) Global
	If StringUtil.Find(asText, "\"") < 0 && StringUtil.Find(asText, "\\") < 0
		Return "\"" + asText + "\""
	EndIf
	string out = "\""
	int len = StringUtil.GetLength(asText)
	int start = 0
	int i = 0
	While i < len
		string c = StringUtil.GetNthChar(asText, i)
		If c == "\"" || c == "\\"
			If i > start  ; a length of 0 means "to the end" to Substring
				out += StringUtil.Substring(asText, start, i - start)
			EndIf
			out += "\\" + c
			start = i + 1
		EndIf
		i += 1
	EndWhile
	If start < len
		out += StringUtil.Substring(asText, start)
	EndIf
	Return out + "\""
EndFunction

; The text without leading and trailing spaces and tabs.
string Function Trim(string asText) Global
	int start = 0
	int stop = StringUtil.GetLength(asText)
	While start < stop && (StringUtil.GetNthChar(asText, start) == " " || StringUtil.GetNthChar(asText, start) == "\t")
		start += 1
	EndWhile
	While stop > start && (StringUtil.GetNthChar(asText, stop - 1) == " " || StringUtil.GetNthChar(asText, stop - 1) == "\t")
		stop -= 1
	EndWhile
	If stop <= start
		Return ""
	EndIf
	Return StringUtil.Substring(asText, start, stop - start)
EndFunction

; The MRB_Losses setting (0 by default): 1 lets NPCs think less of the player through the newer paths (offences
; counted, angry touch scenes, a resentful ex, the partner left behind, the no-show at the altar). Read from the plugin
; rather than a property, so a save made before the setting existed sees it too; a missing form counts as off.
bool Function LossesOn() Global
	GlobalVariable setting = Game.GetFormFromFile(0x000803, "Mantella Living World - Relationships.esp") as GlobalVariable
	Return setting && setting.GetValueInt() == 1
EndFunction

; Relationships' player switch in MantellaLivingWorld/relationships_settings.json, set by the Integration Hub's
; Annoyances group "Grudges": 0 = a relative's recent death or a hit on them is not brought up. A missing key or file is on.
bool Function FamilyGriefOn() Global
	Return JsonUtil.GetIntValue("MantellaLivingWorld/relationships_settings.json", "family_grief", 1) != 0
EndFunction

