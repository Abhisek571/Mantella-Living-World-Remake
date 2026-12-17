Scriptname {MODULE}_Around Hidden
{Who is near, for the modules that look around. Apart from the Common helpers, because it names powerofthree's Papyrus
Extender. Edit only Shared/Scripts/Around.psc: the build writes each module's copy.}

; Everyone alive within afRadius of akCenter, animals and the player too. powerofthree's area search (when installed)
; reaches over outdoor cell borders but misses a persistent NPC moved here by MoveTo; the cell's own list has those.
; The cell functions go by the base form: 43, an NPC record. Not MiscUtil.ScanCellNPCs: it crashes Skyrim VR.
Actor[] Function LivingAround(ObjectReference akCenter, float afRadius) global
	ObjectReference[] inArea
	int areaCount = 0
	If SKSE.GetPluginVersion("powerofthree's Papyrus Extender") >= 0
		inArea = PO3_SKSEFunctions.FindAllReferencesOfFormType(akCenter, 62, afRadius)
		If inArea
			areaCount = inArea.Length
		EndIf
	EndIf
	Cell here = akCenter.GetParentCell()
	int cellCount = 0
	If here
		cellCount = here.GetNumRefs(43)
	EndIf
	Actor[] found = PapyrusUtil.ActorArray(areaCount + cellCount)
	int n = 0
	int i = 0
	While i < areaCount + cellCount
		Actor who = None
		If i < areaCount
			who = inArea[i] as Actor
		Else
			who = here.GetNthRef(i - areaCount, 43) as Actor
			If who && who.GetDistance(akCenter) > afRadius
				who = None
			EndIf
		EndIf
		If who && !who.IsDead() && !who.IsDisabled() && found.Find(who) < 0
			found[n] = who
			n += 1
		EndIf
		i += 1
	EndWhile
	Return PapyrusUtil.ResizeActorArray(found, n)
EndFunction
