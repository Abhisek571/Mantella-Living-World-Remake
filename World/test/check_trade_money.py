"""Offline checks for the gold side of trading by talk: MLWW_Trade itself runs on a made-up game (papyrus_sim.py) together with the
debts. What pays off a debt buys nothing, and only that part; the rest of the gold still counts as payment. No game needed.
usage: py -3 test/check_trade_money.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checklib  # noqa: E402
import papyrus_sim  # noqa: E402
from checklib import check  # noqa: E402

SCRIPTS = os.path.join(ROOT, 'Source', 'Scripts')
NAMES = ('MLWW_Debts', 'MLWW_DebtText', 'MLWW_Loans', 'MLWW_LoanMod', 'MLWW_Purse', 'MLWW_Settle', 'MLWW_Contracts', 'MLWW_Ledger',
         'MLWW_Trade')
WORLD = 'Mantella Living World - World.esp'
START_GOLD = 5000  # papyrus_sim's player
WEEK = 7


class Ware:
    def GetName(self): return 'Iron Sword'
    def GetGoldValue(self): return 100


def new_game(npc_gold=1000):
    """A game without the loan mod, where the player talks with Hod, who does not know them."""
    util = papyrus_sim.Namespace(
        SettingOn=lambda key: True, PlayerName=lambda: 'Kai', Today=lambda: int(game.day), Log=lambda text: None,
        Quote=lambda text: f'"{text}"')
    facts = papyrus_sim.Namespace(Sync=lambda npc: None)
    game = papyrus_sim.Game(SCRIPTS, NAMES, MLWW_Util=util, MLWW_Facts=facts, MLWW_People=papyrus_sim.Namespace())
    trade = game.MLWW_Trade
    for script in NAMES:
        getattr(game, script).Game.IsPluginInstalled = lambda plugin: False
    trade.__dict__.update(
        self='trade quest', Gold=lambda: 'gold', WriteCarry=lambda npc: None, Free=lambda npc: False, TradesFree=lambda npc: False,
        TextBox=lambda: False, FindItem=lambda where, name: Ware(), Done=lambda hud, line: line, Fail=lambda hud, line: 'FAILED ' + line)
    game.forms[0x000808, WORLD], game.forms[0x000809, WORLD] = trade, game.MLWW_Ledger
    game.hod, game.belethor = game.person('Hod', gold=npc_gold), game.person('Belethor', gold=100)
    return game, trade


def owes(game, gold):
    """Gold the player owes Hod (below 0: he owes the player)."""
    game.MLWW_Loans.Lend(game.hod, gold, WEEK)


# --- the player pays ----------------------------------------------------------------------------------------------------
game, trade = new_game()
owes(game, 10)
line = trade.AskGold(game.hod, 500)
check('paid 500 while owing 10: the debt is gone and 490 still counts as payment',
      game.MLWW_Loans.Owed(game.hod) == 0 and trade.Credit(game.hod) == 490, (game.MLWW_Loans.Owed(game.hod), trade.Credit(game.hod)))
check('the line names both parts', '10 gold of it repays' in line and 'the other 490 gold' in line, line)
check('500 gold moved, once', game.player.gold == START_GOLD - 500 and game.hod.gold == 1500, (game.player.gold, game.hod.gold))

game, trade = new_game()
owes(game, 500)
line = trade.AskGold(game.hod, 200)
check('a payment smaller than the debt buys nothing', trade.Credit(game.hod) == 0 and game.MLWW_Loans.Owed(game.hod) == 300)
check('and the line says what is left', 'repays 200 gold' in line and '300 gold still unpaid' in line and 'other' not in line, line)

game, trade = new_game()
owes(game, 500)
line = trade.AskGold(game.hod, 500)
check('exactly the debt: repaid in full, nothing left to buy with', trade.Credit(game.hod) == 0 and 'in full' in line and 'other' not in line, line)

game, trade = new_game()
trade.AskGold(game.hod, 80)
check('no debt: all of it counts as payment', trade.Credit(game.hod) == 80)

game, trade = new_game()
trade.AskGold(game.hod, 300, False, WEEK)
check('gold lent is no payment', trade.Credit(game.hod) == 0 and game.MLWW_Loans.TheyOwe(game.hod) == 300)

# --- gold towards what somebody else owes them ----------------------------------------------------------------------------
game, trade = new_game()
game.MLWW_Debts.Add('owe', 'd1', game.belethor, game.hod, 'Hod', 10, WEEK, '', False)
game.answers += ['Give 500 gold', 'Yes']
line = trade.AskGold(game.hod, 500, True)
check("paid 500, 10 of it for Belethor's debt: 490 still counts as payment", trade.Credit(game.hod) == 490, (trade.Credit(game.hod), line))
game, trade = new_game()
game.MLWW_Debts.Add('owe', 'd1', game.belethor, game.hod, 'Hod', 10, WEEK, '', False)
game.answers += ['Give 500 gold', 'No']
trade.AskGold(game.hod, 500, True)
check('the player says no to that: all 500 counts as payment', trade.Credit(game.hod) == 500, trade.Credit(game.hod))


# --- gold instead of the item asked for -------------------------------------------------------------------------------------
def typed_gold(trade, amount):
    def confirm(question, yes, hint):
        trade.typedGold = True
        return amount
    trade.Confirm = confirm


game, trade = new_game()
owes(game, 30)
typed_gold(trade, 50)
line = trade.AskItem(game.hod, 'Iron Sword', 1, True)
check('50 gold instead of the item: pays the 30 owed, 20 counts as payment',
      game.MLWW_Loans.Owed(game.hod) == 0 and trade.Credit(game.hod) == 20, (game.MLWW_Loans.Owed(game.hod), trade.Credit(game.hod)))
check('the line says so', 'instead of the' in line and '30 gold of it repays' in line, line)

# --- the NPC pays -----------------------------------------------------------------------------------------------------------
game, trade = new_game()
owes(game, -10)
trade.AddCredit(game.hod, 90)
trade.GiveGold(game.hod, 100)
check('Hod owed 10 and pays 100: the other 90 use up the credit', trade.Credit(game.hod) == 0 and game.MLWW_Loans.TheyOwe(game.hod) == 0,
      (trade.Credit(game.hod), game.MLWW_Loans.TheyOwe(game.hod)))
check('he cannot be asked for the same 90 again', trade.GiveGold(game.hod, 90).startswith('FAILED'))
check('100 gold moved, once', game.player.gold == START_GOLD + 100 and game.hod.gold == 900)

# --- a loan whose gold does not arrive ---------------------------------------------------------------------------------------
game, trade = new_game(npc_gold=50)
trade.MLWW_LoanMod = papyrus_sim.Namespace(
    On=lambda: True, IsLender=lambda npc: True, MaxLoan=lambda npc: 1000, Rate=lambda npc, asked: 0, RateText=lambda rate: '')
game.player.AddItem = lambda form, count=1, silent=False: None  # the player's pack takes nothing
line = trade.GiveGold(game.hod, 600, WEEK)
check('a loan that does not arrive leaves nobody richer', line.startswith('FAILED') and game.hod.gold == 50 and game.player.gold == START_GOLD,
      (line, game.hod.gold, game.player.gold))
check('and no debt', game.MLWW_Loans.Owed(game.hod) == 0)

print(f'{checklib.fails} failed')
sys.exit(1 if checklib.fails else 0)
