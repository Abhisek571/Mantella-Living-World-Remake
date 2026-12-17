Scriptname SKI_ConfigBase extends Quest
{Compile only: the functions of SkyUI's menu script that Mantella Remake's MCM calls, as compiling the wheel checks that script
too. The real script is used in the game.}

string Property ModName Auto
string[] Property Pages Auto
string Property CurrentPage Auto
int Property CurrentVersion Auto
int Property OPTION_FLAG_NONE = 0 AutoReadOnly
int Property OPTION_FLAG_DISABLED = 1 AutoReadOnly
int Property OPTION_FLAG_WITH_UNMAP = 4 AutoReadOnly
int Property TOP_TO_BOTTOM = 2 AutoReadOnly

Event OnConfigInit()
EndEvent
Event OnConfigOpen()
EndEvent
Event OnConfigClose()
EndEvent
Event OnConfigRegister()
EndEvent
Event OnVersionUpdate(int version)
EndEvent
Event OnGameReload()
EndEvent
Event OnPageReset(string page)
EndEvent
Event OnOptionHighlight(int option)
EndEvent
Event OnOptionSelect(int option)
EndEvent
Event OnOptionDefault(int option)
EndEvent
Event OnOptionSliderOpen(int option)
EndEvent
Event OnOptionSliderAccept(int option, float value)
EndEvent
Event OnOptionMenuOpen(int option)
EndEvent
Event OnOptionMenuAccept(int option, int index)
EndEvent
Event OnOptionInputOpen(int option)
EndEvent
Event OnOptionInputAccept(int option, string value)
EndEvent
Event OnOptionKeyMapChange(int option, int keyCode, string conflictControl, string conflictName)
EndEvent

int Function GetVersion()
	Return 1
EndFunction
bool Function ShowMessage(string message, bool withCancel = true, string acceptLabel = "$Accept", string cancelLabel = "$Cancel")
	Return false
EndFunction
Function ForcePageReset()
EndFunction
Function SetInfoText(string text)
EndFunction
Function SetCursorPosition(int position)
EndFunction
Function SetCursorFillMode(int fillMode)
EndFunction
int Function AddEmptyOption()
	Return 0
EndFunction
int Function AddHeaderOption(string text, int flags = 0)
	Return 0
EndFunction
int Function AddTextOption(string text, string value, int flags = 0)
	Return 0
EndFunction
int Function AddToggleOption(string text, bool checked, int flags = 0)
	Return 0
EndFunction
int Function AddSliderOption(string text, float value, string formatString = "{0}", int flags = 0)
	Return 0
EndFunction
int Function AddMenuOption(string text, string value, int flags = 0)
	Return 0
EndFunction
int Function AddKeyMapOption(string text, int keyCode, int flags = 0)
	Return 0
EndFunction
int Function AddInputOption(string text, string value, int flags = 0)
	Return 0
EndFunction
Function SetOptionFlags(int option, int flags, bool noUpdate = false)
EndFunction
Function SetTextOptionValue(int option, string value, bool noUpdate = false)
EndFunction
Function SetToggleOptionValue(int option, bool checked, bool noUpdate = false)
EndFunction
Function SetSliderOptionValue(int option, float value, string formatString = "{0}", bool noUpdate = false)
EndFunction
Function SetMenuOptionValue(int option, string value, bool noUpdate = false)
EndFunction
Function SetKeymapOptionValue(int option, int keyCode, bool noUpdate = false)
EndFunction
Function SetInputOptionValue(int option, string value, bool noUpdate = false)
EndFunction
Function SetSliderDialogStartValue(float value)
EndFunction
Function SetSliderDialogDefaultValue(float value)
EndFunction
Function SetSliderDialogRange(float minValue, float maxValue)
EndFunction
Function SetSliderDialogInterval(float value)
EndFunction
Function SetInputDialogStartText(string text)
EndFunction
Function LoadCustomContent(string source, float x = 0.0, float y = 0.0)
EndFunction
Function UnloadCustomContent()
EndFunction
