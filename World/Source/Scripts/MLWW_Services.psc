Scriptname MLWW_Services extends MLWW_Job
{Mantella Living World - World: work people do for the player by talking (one action, Service). A priest blesses with the
shrine of their god that stands near them, a smith tempers what the player wears or holds, a court wizard or spell
merchant refills an enchanted weapon's charge. The action is only offered to them (int service in the NPC's file). The
price is asked Yes/No first and the gold leaves the player only once the work is done.
Also what people keep safe for the player (Trade, kind keep_safe): a box of the player's things per keeper, which never
resets and which nobody sells, wears or loses. It comes back by itself when the keeper dies or is gone.}

string Property ACTION_SERVICE = "mantella_mlww_service" AutoReadOnly
string Property KEY_BOX = "MLWW_SafeBox" AutoReadOnly       ; on a keeper: their box
string Property KEY_KEEPER = "MLWW_SafeKeeper" AutoReadOnly ; on a box: whose it is
string Property KEY_BOXES = "MLWW_SafeBoxes" AutoReadOnly   ; every box of this save
string Property KEY_SAFE_TEXT = "MLWW_KeepsSafe" AutoReadOnly   ; on a keeper: what they keep, as they are told it
string Property KEY_SAFE_DAY = "MLWW_KeepsSafeDay" AutoReadOnly
float Property SHRINE_RANGE = 4000.0 AutoReadOnly
float Property TEMPER_SHARE = 0.25 AutoReadOnly   ; of the item's value, for each tier gained
float Property CHARGE_PRICE = 0.12 AutoReadOnly   ; gold per point of charge: about what the soul gems cost
int Property SMALLEST_PRICE = 20 AutoReadOnly
int Property FIRST_TIER_SKILL = 14 AutoReadOnly   ; Smithing for Fine...
float Property SKILL_PER_TIER = 17.0 AutoReadOnly ; ...and for each tier above it
int Property BEST_TIER = 6 AutoReadOnly           ; Legendary
int Property DIBELLA_DONE = 200 AutoReadOnly      ; The Heart of Dibella
int Property SHOWN_THINGS = 6 AutoReadOnly

Function Register()
	RegisterForModEvent("MantellaConversation_Advanced_Action_" + ACTION_SERVICE, "OnService")
	RegisterForModEvent("MantellaConversation_NPC_Added", "OnNpcAdded")
EndFunction

Event OnNpcAdded(Form akActor)
	Actor npc = akActor as Actor
	If !npc || npc == PlayerRef || npc.IsDead()
		Return
	EndIf
	string path = MLWW_Common.NpcFile(npc)
	int able = (IsPriest(npc) || IsSmith(npc) || IsEnchanter(npc)) as int
	If !MLWW_Common.FileIsOthers(npc, path) && JsonUtil.GetIntValue(path, "service", 0) != able
		JsonUtil.SetIntValue(path, "service", able)
		JsonUtil.Save(path)
	EndIf
EndEvent

Event OnService(Form akSpeaker, Form akConversation, int aiArguments)
	Serve(akSpeaker as Actor, SKSE_HTTP.getString(aiArguments, "kind", ""), SKSE_HTTP.getString(aiArguments, "item", ""), SKSE_HTTP.getString(aiArguments, "god", ""))
	MLWW_Common.ActionDone(ACTION_SERVICE)
EndEvent

; Returns the event line, for tests.
string Function Serve(Actor akNpc, string asKind, string asItem, string asGod)
	If !akNpc || akNpc.IsDead()
		Return Fail("Nobody is there to do it", "nobody was there to do it")
	ElseIf asKind == "bless"
		Return Bless(akNpc, asGod)
	ElseIf asKind == "temper"
		Return Temper(akNpc, asItem)
	ElseIf asKind == "recharge"
		Return Recharge(akNpc)
	EndIf
	Return Fail("Nothing done: no service was named", "the game was not told which service")
EndFunction

; ---------------------------------------------------------------------------
; Blessings
; ---------------------------------------------------------------------------

; A priest by class or temple, children and those who only sweep the temple left out.
bool Function IsPriest(Actor akNpc)
	ActorBase base = akNpc.GetActorBase()
	int id = base.GetFormID()
	If MLWW_Common.IsMinor(akNpc) || id == 0x013BBE || id == 0x01E82C  ; Ahlam, Fjotra
		Return false
	ElseIf id == 0x01364D || base.GetClass() == Game.GetFormFromFile(0x013276, "Skyrim.esm") as Class  ; Runil; Priest
		Return true
	EndIf
	int[] temples = new int[5]
	temples[0] = 0x0656EA  ; Markarth
	temples[1] = 0x0A2526  ; Riften
	temples[2] = 0x0C13FD  ; Solitude
	temples[3] = 0x0ECC44  ; Whiterun
	temples[4] = 0x103961  ; Windhelm
	Return InAny(akNpc, temples)
EndFunction

bool Function InAny(Actor akNpc, int[] akFactions)
	int i = 0
	While i < akFactions.Length
		Faction group = Game.GetFormFromFile(akFactions[i], "Skyrim.esm") as Faction
		If group && akNpc.IsInFaction(group)
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

string[] Function Gods()
	string[] names = new string[9]
	names[0] = "Akatosh"
	names[1] = "Arkay"
	names[2] = "Dibella"
	names[3] = "Julianos"
	names[4] = "Kynareth"
	names[5] = "Mara"
	names[6] = "Stendarr"
	names[7] = "Talos"
	names[8] = "Zenithar"
	Return names
EndFunction

; The game's shrines, in the order of Gods().
int[] Function Shrines()
	int[] ids = new int[9]
	ids[0] = 0x0D9883
	ids[1] = 0x071854
	ids[2] = 0x0D9881
	ids[3] = 0x0D9885
	ids[4] = 0x0D987F
	ids[5] = 0x0D9887
	ids[6] = 0x0D987D
	ids[7] = 0x100780
	ids[8] = 0x0D987B
	Return ids
EndFunction

; The working shrine of that god near the priest, or None.
ObjectReference Function ShrineNear(Actor akNpc, int aiGod)
	Form base = Game.GetFormFromFile(Shrines()[aiGod], "Skyrim.esm")
	ObjectReference shrine = Game.FindClosestReferenceOfTypeFromRef(base, akNpc, SHRINE_RANGE)
	If shrine && !shrine.IsDisabled() && shrine.GetParentCell() == akNpc.GetParentCell()
		Return shrine
	EndIf
	Return None
EndFunction

string Function Bless(Actor akNpc, string asGod = "")
	string who = akNpc.GetDisplayName()
	string player = MLWW_Util.PlayerName()
	If !IsPriest(akNpc)
		Return Fail(who + " is no priest", who + " is no priest and cannot give a blessing")
	EndIf
	string[] names = Gods()
	ObjectReference chosen = None
	string god = ""
	string others = ""
	int found = 0
	int i = 0
	While i < names.Length
		ObjectReference shrine = ShrineNear(akNpc, i)
		If shrine
			found += 1
			others = Joined(others, names[i])
			If !chosen && (asGod == "" || StringUtil.Find(asGod, names[i]) >= 0)
				chosen = shrine
				god = names[i]
			EndIf
		EndIf
		i += 1
	EndWhile
	If found == 0
		Return Fail("No shrine is near " + who, "there is no shrine here to bless at")
	ElseIf asGod == "" && found > 1
		Return Fail(who + " asks which god you mean", player + " has not said whose blessing; the shrines here are of " + others)
	ElseIf !chosen
		Return Fail("No shrine of " + asGod + " is here", "there is no shrine of " + asGod + " here, only of " + others)
	ElseIf god == "Dibella" && InMarkarthTemple(akNpc) && !DibellaOpen()
		Return Fail("The inner temple of Dibella is closed", "the temple has no Sybil now, and its inner sanctum gives no blessings to outsiders until she is found")
	EndIf
	; read from the shrine, so a mod's own blessing is the one given; the shrine itself is not used
	TempleBlessingScript altar = chosen as TempleBlessingScript
	If !altar || !altar.TempleBlessing
		Return Fail("This shrine gives no blessing", "this shrine gives no blessing")
	EndIf
	altar.TempleBlessing.Cast(PlayerRef, PlayerRef)
	Return Done(who + " blessed you in the name of " + god, who + " blessed " + player + " in the name of " + god + "; it is felt, and any disease is gone")
EndFunction

bool Function InMarkarthTemple(Actor akNpc)
	Faction temple = Game.GetFormFromFile(0x0656EA, "Skyrim.esm") as Faction
	Return temple && akNpc.IsInFaction(temple)
EndFunction

bool Function DibellaOpen()
	Quest heart = Game.GetFormFromFile(0x023B6C, "Skyrim.esm") as Quest
	Return !heart || heart.GetStageDone(DIBELLA_DONE)
EndFunction

; ---------------------------------------------------------------------------
; Smiths
; ---------------------------------------------------------------------------

bool Function IsSmith(Actor akNpc)
	int[] jobs = new int[1]
	jobs[0] = 0x05091D  ; JobBlacksmithFaction
	Return !MLWW_Common.IsMinor(akNpc) && InAny(akNpc, jobs)
EndFunction

; The tier this smith reaches: 1 Fine to 6 Legendary, 0 for none.
int Function TierOf(Actor akNpc)
	int skill = akNpc.GetActorValue("Smithing") as int
	If skill < FIRST_TIER_SKILL
		Return 0
	EndIf
	int tier = 1 + Math.Floor((skill - FIRST_TIER_SKILL) / SKILL_PER_TIER)
	If tier > BEST_TIER
		Return BEST_TIER
	EndIf
	Return tier
EndFunction

string Function TierName(int aiTier)
	string[] names = new string[7]
	names[0] = "plain"
	names[1] = "Fine"
	names[2] = "Superior"
	names[3] = "Exquisite"
	names[4] = "Flawless"
	names[5] = "Epic"
	names[6] = "Legendary"
	Return names[aiTier]
EndFunction

; What the player has on or in hand: 0 right hand, 1 left hand, 2 shield, 3 body, 4 head, 5 hands, 6 feet.
int Function Slots()
	Return 7
EndFunction

int Function SlotMask(int aiSlot)
	int[] masks = new int[7]
	masks[2] = 0x200
	masks[3] = 0x4
	masks[4] = 0x2
	masks[5] = 0x8
	masks[6] = 0x80
	Return masks[aiSlot]
EndFunction

Form Function InSlot(int aiSlot)
	If aiSlot == 0
		Return PlayerRef.GetEquippedWeapon(false)
	ElseIf aiSlot == 1
		Return PlayerRef.GetEquippedWeapon(true)
	EndIf
	Return PlayerRef.GetWornForm(SlotMask(aiSlot))
EndFunction

; WornObject's hand for a slot: 1 right, 0 left (and armour).
int Function HandOf(int aiSlot)
	Return (aiSlot == 0) as int
EndFunction

; The slot the named thing is in; the weapon in the right hand when nothing is named. -1 when it is not worn or held.
int Function SlotOf(string asItem)
	int i = 0
	While i < Slots()
		Form thing = InSlot(i)
		If thing && (asItem == "" || StringUtil.Find(thing.GetName(), asItem) >= 0 || StringUtil.Find(asItem, thing.GetName()) >= 0)
			Return i
		EndIf
		i += 1
	EndWhile
	Return -1
EndFunction

string Function Temper(Actor akNpc, string asItem)
	string who = akNpc.GetDisplayName()
	string player = MLWW_Util.PlayerName()
	If !IsSmith(akNpc)
		Return Fail(who + " is no smith", who + " is no smith")
	EndIf
	int slot = SlotOf(asItem)
	If slot < 0
		Return Fail("Wear it or hold it first", player + " does not wear or hold that; a smith works on what is worn or in hand")
	EndIf
	Form thing = InSlot(slot)
	Armor worn = thing as Armor
	If worn && worn.GetArmorRating() == 0
		Return Fail("Clothes cannot be tempered", player + "'s " + thing.GetName() + " is clothing, nothing a smith can improve")
	EndIf
	float health = WornObject.GetItemHealthPercent(PlayerRef, HandOf(slot), SlotMask(slot))
	int now = Math.Floor((health - 1.0) * 10.0 + 0.5)
	int tier = TierOf(akNpc)
	If tier <= now
		Return Fail(who + " cannot improve your " + thing.GetName(), player + "'s " + thing.GetName() + " is already as good as " + who + " can make it")
	EndIf
	int price = Price(thing.GetGoldValue() * TEMPER_SHARE * (tier - now))
	string refused = Agree(akNpc, "temper your " + thing.GetName() + " to " + TierName(tier), price)
	If refused != ""
		Return refused
	EndIf
	If InSlot(slot) != thing
		Return Fail("You no longer have it on", player + " put the " + thing.GetName() + " away")
	EndIf
	WornObject.SetItemHealthPercent(PlayerRef, HandOf(slot), SlotMask(slot), 1.0 + tier * 0.1)
	If WornObject.GetItemHealthPercent(PlayerRef, HandOf(slot), SlotMask(slot)) <= health
		Return Fail("The " + thing.GetName() + " could not be improved", "the " + thing.GetName() + " could not be improved; nothing was paid")
	EndIf
	Pay(akNpc, price)
	Return Done("Your " + thing.GetName() + " is " + TierName(tier) + " now (" + price + " gold)", who + " tempered " + player + "'s " + thing.GetName() + ": it is " + TierName(tier) + " now; " + player + " paid " + price + " gold")
EndFunction

; ---------------------------------------------------------------------------
; Court wizards and spell merchants
; ---------------------------------------------------------------------------

bool Function IsEnchanter(Actor akNpc)
	int[] jobs = new int[2]
	jobs[0] = 0x05091E  ; JobCourtWizardFaction
	jobs[1] = 0x050921  ; JobSpellFaction
	Return !MLWW_Common.IsMinor(akNpc) && InAny(akNpc, jobs)
EndFunction

string Function Recharge(Actor akNpc)
	string who = akNpc.GetDisplayName()
	string player = MLWW_Util.PlayerName()
	If !IsEnchanter(akNpc)
		Return Fail(who + " cannot recharge a weapon", who + " does not know how to refill an enchantment")
	EndIf
	int slot = 0
	float full = WornObject.GetItemMaxCharge(PlayerRef, 1, 0)
	string charge = "RightItemCharge"
	If full <= 0.0
		slot = 1
		full = WornObject.GetItemMaxCharge(PlayerRef, 0, 0)
		charge = "LeftItemCharge"
	EndIf
	Form thing = InSlot(slot)
	If full <= 0.0 || !thing
		Return Fail("Hold the enchanted weapon first", player + " holds no enchanted weapon")
	EndIf
	float missing = full - PlayerRef.GetActorValue(charge)
	If missing < 1.0
		Return Fail("Your " + thing.GetName() + " is fully charged", "the " + thing.GetName() + " is fully charged")
	EndIf
	int price = Price(missing * CHARGE_PRICE)
	string refused = Agree(akNpc, "refill the charge of your " + thing.GetName(), price)
	If refused != ""
		Return refused
	EndIf
	If InSlot(slot) != thing
		Return Fail("You no longer hold it", player + " put the " + thing.GetName() + " away")
	EndIf
	PlayerRef.RestoreActorValue(charge, missing)
	If PlayerRef.GetActorValue(charge) <= full - missing
		Return Fail("The " + thing.GetName() + " could not be recharged", "the " + thing.GetName() + " could not be recharged; nothing was paid")
	EndIf
	Pay(akNpc, price)
	Return Done("Your " + thing.GetName() + " is charged (" + price + " gold)", who + " refilled the enchantment of " + player + "'s " + thing.GetName() + "; " + player + " paid " + price + " gold")
EndFunction

; ---------------------------------------------------------------------------
; The price
; ---------------------------------------------------------------------------

int Function Price(float afGold)
	int price = Math.Ceiling(afGold)
	If price < SMALLEST_PRICE
		Return SMALLEST_PRICE
	EndIf
	Return price
EndFunction

; "" when the player can pay and says yes, else the line that was sent.
string Function Agree(Actor akNpc, string asWork, int aiPrice)
	string who = akNpc.GetDisplayName()
	int purse = PlayerRef.GetItemCount(MLWW_Purse.Gold())
	If purse < aiPrice
		Return Fail("It costs " + aiPrice + " gold, you have " + purse, "it costs " + aiPrice + " gold and " + MLWW_Util.PlayerName() + " has only " + purse)
	ElseIf SkyMessage.Show(who + " will " + asWork + " for " + aiPrice + " gold. You have " + purse + " gold.", "Yes", "No") != "Yes"
		Return Fail("You kept your gold", MLWW_Util.PlayerName() + " did not want it for " + aiPrice + " gold")
	EndIf
	Return ""
EndFunction

Function Pay(Actor akNpc, int aiPrice)
	MLWW_Purse.Move(PlayerRef, akNpc, aiPrice)
EndFunction

; ---------------------------------------------------------------------------
; Kept safe
; ---------------------------------------------------------------------------

; Opens what this person keeps for the player: things go in and come back out, each exactly as it was. Quest items stay
; with the player (the game's own rule).
string Function KeepSafe(Actor akNpc)
	string who = akNpc.GetDisplayName()
	string player = MLWW_Util.PlayerName()
	If MLWW_Common.IsMinor(akNpc)
		Return Fail(who + " is a child", who + " is a child and should not be asked to guard things")
	EndIf
	ObjectReference box = BoxOf(akNpc)
	If !box
		Return Fail("Nothing can be kept safe now", "nothing could be handed over for safekeeping")
	EndIf
	int before = box.GetNumItems()
	box.Activate(PlayerRef, true)
	int tries = 0
	While !UI.IsMenuOpen("ContainerMenu") && tries < 20  ; it can open late
		Utility.WaitMenuMode(0.1)
		tries += 1
	EndWhile
	Utility.Wait(0.3)  ; runs on when the menu is closed
	string things = Things(box)
	WriteSafe(akNpc, things)
	If things == ""
		If before > 0
			Return Done("You took everything back from " + who, player + " took back everything " + who + " had kept safe")
		EndIf
		Return Done("You left nothing with " + who, player + " left nothing with " + who + " after all")
	EndIf
	Return Done(who + " keeps safe: " + things, who + " keeps these safe for " + player + " until asked for them: " + things)
EndFunction

ObjectReference Function BoxOf(Actor akNpc)
	ObjectReference box = StorageUtil.GetFormValue(akNpc, KEY_BOX) as ObjectReference
	If box
		Return Listed(box, akNpc)
	EndIf
	Container kind = Game.GetFormFromFile(0x00080C, "Mantella Living World - World.esp") as Container
	ObjectReference away = Game.GetFormFromFile(0x0172B6, "Skyrim.esm") as ObjectReference  ; in a cell nobody can enter
	If !kind || !away
		Return None
	EndIf
	box = away.PlaceAtMe(kind, 1, true, false)
	If box
		StorageUtil.SetFormValue(akNpc, KEY_BOX, box)
		Listed(box, akNpc)
	EndIf
	Return box
EndFunction

; The box, sure to be watched by GiveBackFromTheDead (also one that was handed back once and is used again).
ObjectReference Function Listed(ObjectReference akBox, Actor akNpc)
	StorageUtil.SetFormValue(akBox, KEY_KEEPER, akNpc)
	StorageUtil.FormListAdd(None, KEY_BOXES, akBox, false)
	Return akBox
EndFunction

string Function Things(ObjectReference akBox)
	string list = ""
	int count = akBox.GetNumItems()
	int i = 0
	While i < count && i < SHOWN_THINGS
		list = Joined(list, akBox.GetNthForm(i).GetName())
		i += 1
	EndWhile
	If count > SHOWN_THINGS
		list += " and " + (count - SHOWN_THINGS) + " more"
	EndIf
	Return list
EndFunction

; Kept on the person, so it goes back with an older save and stays with this guard: a named NPC's file gets it from
; MLWW_Facts, anyone else hears it at each talk (MLWW_Personal.Line), as guards of one kind share a file.
Function WriteSafe(Actor akNpc, string asThings)
	If asThings == ""
		StorageUtil.UnsetStringValue(akNpc, KEY_SAFE_TEXT)
	Else
		StorageUtil.SetStringValue(akNpc, KEY_SAFE_TEXT, akNpc.GetDisplayName() + " keeps safe for " + MLWW_Util.PlayerName() + ": " + asThings)
		StorageUtil.SetIntValue(akNpc, KEY_SAFE_DAY, MLWW_Util.Today())
	EndIf
	MLWW_Facts.Sync(akNpc)
EndFunction

Function GameLoaded()
	GiveBackFromTheDead()
EndFunction

Function LocationChanged(Location akOldLoc, Location akNewLoc)
	GiveBackFromTheDead()
EndFunction

; A keeper who is dead or taken out of the world, or whose mod is gone, no longer keeps anything.
Function GiveBackFromTheDead()
	int i = StorageUtil.FormListCount(None, KEY_BOXES)
	While i > 0
		i -= 1
		ObjectReference box = StorageUtil.FormListGet(None, KEY_BOXES, i) as ObjectReference
		Actor keeper = StorageUtil.GetFormValue(box, KEY_KEEPER) as Actor
		If !keeper || keeper.IsDead() || keeper.IsDisabled()
			If box && box.GetNumItems() > 0
				string name = "someone who is gone"
				If keeper
					name = keeper.GetDisplayName()
				EndIf
				box.RemoveAllItems(PlayerRef, true, true)
				MLWW_Common.Hud("What " + name + " kept safe for you is back with you")
			EndIf
			StorageUtil.FormListRemoveAt(None, KEY_BOXES, i)
			If keeper
				StorageUtil.UnsetFormValue(keeper, KEY_BOX)
				WriteSafe(keeper, "")
			EndIf
		EndIf
	EndWhile
EndFunction

string Function Done(string asHud, string asFact)
	string line = "(" + asFact + ".)"
	MLWW_Util.Result("service", asHud, line)
	Return line
EndFunction

string Function Fail(string asHud, string asWhy)
	string line = "(Nothing happened: " + asWhy + ".)"
	MLWW_Util.Result("service", asHud, line)
	Return line
EndFunction

string Function Joined(string asList, string asItem)
	If asList == ""
		Return asItem
	EndIf
	Return asList + ", " + asItem
EndFunction
