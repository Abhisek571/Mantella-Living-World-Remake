Scriptname MLWR_WheelHub Hidden
{The Conversation Wheel's options that use the Integration Hub: less chatter, and Direct. Ask MLWR_Modules.MissingForHub()
first.}

; ---------------------------------------------------------------------------
; Less chatter: two of the groups on the Annoyances page, off until it is picked again
; ---------------------------------------------------------------------------

; Their places in MLW_Annoyances.Groups().
int Function REMARKS() global  ; follower remarks and party banter
	Return 1
EndFunction

int Function REMINDERS() global  ; reminders and repeated remarks
	Return 5
EndFunction

string Function KEY_OLD() global  ; on the save, plus the group's number: whether the group was on before
	Return "MLWR_ChatterBefore"
EndFunction

bool Function IsOn(int aiGroup) global
	Return MLW_Annoyances.GroupState(aiGroup) == 1
EndFunction

; Calm only while both are still off: a group switched on again in the MCM or on the page counts.
bool Function IsCalm() global
	Return StorageUtil.HasIntValue(None, KEY_OLD() + REMARKS()) && !IsOn(REMARKS()) && !IsOn(REMINDERS())
EndFunction

Function ToggleCalm() global
	MLW_Annoyances.ApplyAll()  ; takes a choice made on the page since, so that one cannot undo this one
	bool wasCalm = IsCalm()
	If wasCalm
		BringBack(REMARKS())
		BringBack(REMINDERS())
	Else
		Silence(REMARKS())
		Silence(REMINDERS())
	EndIf
	MLW_Annoyances.ApplyAll()
	If wasCalm
		Debug.Notification("Remarks and reminders are as before")
	Else
		Debug.Notification("Fewer remarks and reminders until you pick this again")
	EndIf
EndFunction

Function Silence(int aiGroup) global
	If IsOn(aiGroup) || !StorageUtil.HasIntValue(None, KEY_OLD() + aiGroup)  ; off by our own hand: what was before stays noted
		StorageUtil.SetIntValue(None, KEY_OLD() + aiGroup, IsOn(aiGroup) as int)
	EndIf
	MLW_Annoyances.SetGroup(aiGroup, 0)
EndFunction

Function BringBack(int aiGroup) global
	MLW_Annoyances.SetGroup(aiGroup, StorageUtil.GetIntValue(None, KEY_OLD() + aiGroup, 1))
	StorageUtil.UnsetIntValue(None, KEY_OLD() + aiGroup)
EndFunction

; ---------------------------------------------------------------------------
; Direct
; ---------------------------------------------------------------------------

; "Just this scene" tells the NPCs the typed text once, word for word. "Until I release it" is the Hub's Absolute Command.
Function Direct(MantellaRepository akRepository, MantellaConversation akTalk) global
	string pick = "Just this scene"
	If MLWR_Modules.MissingForHub() == ""
		pick = SkyMessage.Show("Say what happens, or what they believe.\n\nHow long does it hold?", "Just this scene", "Until I release it", "Cancel")
	EndIf
	If pick == "Until I release it"
		MLW_Command.Give()
	ElseIf pick == "Just this scene"
		DirectOnce(akRepository, akTalk)
	EndIf
EndFunction

; Not Mantella Remake's own event with a hint: closing that text box makes a surprise happen, and its writer changes the words.
Function DirectOnce(MantellaRepository akRepository, MantellaConversation akTalk) global
	UIExtensions.InitMenu("UITextEntryMenu")
	UIExtensions.OpenMenu("UITextEntryMenu")
	string text = UIExtensions.GetMenuResultString("UITextEntryMenu")
	If text != "" && akTalk.IsRunning()
		MLWR_Ask.Happens(akRepository, akTalk, text)
	EndIf
EndFunction
