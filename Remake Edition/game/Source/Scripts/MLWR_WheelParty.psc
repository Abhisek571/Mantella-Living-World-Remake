Scriptname MLWR_WheelParty Hidden
{The Conversation Wheel's party options, done by the Followers module, which shows the result on screen and tells the NPCs.
The module is optional: ask MLWR_Modules.MissingForParty() first. Its script types are only named here.}

MLWF_Main Function Followers() global
	Return Game.GetFormFromFile(0x000800, "Mantella Living World - Followers.esp") as MLWF_Main
EndFunction

bool Function InParty(Actor akActor) global
	If !akActor.IsPlayerTeammate()
		Return false  ; a quick answer for most people: the framework makes every member a teammate
	EndIf
	MLWF_Main main = Followers()
	nwsFollowerControllerScript nff = main.Controller()
	Return nff && main.InParty(nff, akActor)
EndFunction

; Why someone outside the party cannot even be asked; "" for everyone else. They decide for themselves.
string Function CannotAsk(Actor akActor) global
	MLWF_Main main = Followers()
	If main.IsMinor(akActor)
		Return "Never a child"
	ElseIf main.IsJarl(akActor)
		Return "A Jarl must rule the hold"
	ElseIf akActor.IsPlayerTeammate() && !main.IsMantellaFollower(akActor)
		Return "Travels with you already"
	EndIf
	Return ""
EndFunction

; The party members near the player who are free to talk and not in the talk yet, nearest first.
Actor[] Function NearbyMembers(MantellaConversation akTalk) global
	MLWF_Main main = Followers()
	Actor[] members = main.PartyMembers(main.Controller())
	Actor player = Game.GetPlayer()
	int most = MantellaWheel.MAX_COMPANIONS()
	Actor[] found = PapyrusUtil.ActorArray(most)
	float[] distances = Utility.CreateFloatArray(most)
	int count = 0
	int i = 0
	While i < members.Length
		Actor member = members[i]
		If member && member.Is3DLoaded() && MantellaWheel.IsFreeCompanion(member, akTalk)
			float distance = player.GetDistance(member)
			If distance <= MantellaWheel.COMPANION_RANGE()
				count = MantellaWheel.InsertByDistance(found, distances, count, most, member, distance)
			EndIf
		EndIf
		i += 1
	EndWhile
	Actor[] result = PapyrusUtil.ActorArray(count)
	i = 0
	While i < count
		result[i] = found[i]
		i += 1
	EndWhile
	Return result
EndFunction

Function WaitOrFollow(Actor akActor) global
	MLWF_Main main = Followers()
	If akActor.GetActorValue("WaitingForPlayer") > 0
		main.Order(main.ORDER_FOLLOW, akActor)
	Else
		main.Order(main.ORDER_WAIT, akActor)
	EndIf
EndFunction

Function ComeHere() global
	Followers().Gather()
EndFunction

Function PickFightStyle(Actor akActor) global
	MLWF_Main main = Followers()
	string pick = SkyMessage.Show("How should " + akActor.GetDisplayName() + " fight?", "Blade", "Bow", "Magic", "Keep out of fights", "Fight again", "Cancel")
	If pick == "Blade"
		main.Order(main.ORDER_STYLE, akActor, "melee")
	ElseIf pick == "Bow"
		main.Order(main.ORDER_STYLE, akActor, "ranged")
	ElseIf pick == "Magic"
		main.Order(main.ORDER_STYLE, akActor, "magic")
	ElseIf pick == "Keep out of fights"
		main.Order(main.ORDER_PASSIVE, akActor)
	ElseIf pick == "Fight again"
		main.Order(main.ORDER_AGGRESSIVE, akActor)
	EndIf
EndFunction

; The trade window. Clothes handed over there are put on and become their outfit for this kind of place.
Function OpenGear(Actor akActor) global
	MLWF_Main main = Followers()
	main.Order(main.ORDER_WEAR, akActor)
EndFunction

Function Relax() global
	Followers().Relax()
EndFunction

Function PartWays(Actor akActor) global
	MLWF_Main main = Followers()
	main.Order(main.ORDER_LEAVE, akActor)
EndFunction
