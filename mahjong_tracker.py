
import sqlite3
import os
import platform
import re
from datetime import datetime
import inquirer
from inquirer import themes

# --- Constants ---
DB_FILE = "mahjong_scores.db"
GREEN = '\033[92m'
RED = '\033[91m'
WHITE = '\033[97m'
RESET = '\033[0m'

def clear_screen():
    os.system('cls' if platform.system() == "Windows" else 'clear')

def setup_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS players (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE)")
    cursor.execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY,
        session_id INTEGER,
        match_number INTEGER NOT NULL,
        player1_id INTEGER, player2_id INTEGER, player3_id INTEGER,
        player1_delta REAL, player2_delta REAL, player3_delta REAL,
        description TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE)
    """)
    cursor.execute("PRAGMA foreign_keys = ON;")
    conn.commit()
    conn.close()

class MahjongTracker:
    def __init__(self):
        self.conn = sqlite3.connect(DB_FILE)
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON;")
        self.theme = themes.GreenPassion()
        self.GREEN = '\033[92m'
        self.RED = '\033[91m'
        self.WHITE = '\033[97m'
        self.RESET = '\033[0m'

    def run(self):
        self.display_splash_screen()
        self.display_main_menu()

    # --- Main Flow & Screens ---
    def display_splash_screen(self):
        clear_screen()
        zhong = (self.RED,
                 "                        ...                                 ",
                 "                       =***+-                               ",
                 "                      +*****+.                              ",
                 "                      +-*****+                              ",
                 "                      = ******                              ",
                 "                        *****-                              ",
                 "                        *****.                              ",
                 "                       .*****=:::----=+++:                  ",
                 "                       -*******************=.               ",
                 "                    .:=*********++=: .*******+:             ",
                 "                 .-+*********+.      -*********.            ",
                 "      =.       :+************.      =*********+             ",
                 "      +*-    :+******++*****+     .+*********-.             ",
                 "      -**+..=****=:.   =****-    :*********-.               ",
                 "      .****+***+.      -****=  .=********-.                 ",
                 "       +******+        -*****:-********-.                   ",
                 "       =******.        =*************:                      ",
                 "       :*****+   .:::-=*************-                       ",
                 "        ******--+********************:                      ",
                 "        -*********************+++****.                      ",
                 "         =*****=*************:    ...                       ",
                 "          -***=  :--:.:*****+                               ",
                 "           .+*=        *****=                               ",
                 "             .         *****:                               ",
                 "                       *****.                               ",
                 "                       +****                                ",
                 "                       +***+                                ",
                 "                       +***=                                ",
                 "                       =***-                                ",
                 "                       =***:                                ",
                 "                       -***:                                ",
                 "                       -***.                                ",
                 "                       :***                                 ",
                 "                        **=                                 ",
                 "                        =*-                                 ",
                 "                        .*.                                 ",
                 "                         .                                   ")
        fa = (self.GREEN,
                "                                                            ",
                "                            :=-.                            ",
                "                 ::         *##*:                           ",
                "               .+##+.       *###*:                          ",
                "              -*####=      .*#####+.                        ",
                "            :*######*    .=*##*=-+##=.                      ",
                "           .=+++#####   :*###+.  =###*:                     ",
                "               .*###*  :*####=.:=######=                    ",
                "               +####- .**+=#######*+==**:                   ",
                "              =####-  .:  .######*.    .                    ",
                "             =###*-     .-*######+                          ",
                "           :+###*-    :=**=-:.:+##+.                        ",
                "        .=*####*:    :=:.       =###=.                      ",
                "        .*####*:           .:--. :*###+:                    ",
                "         :*##+. .-++-  .=+*####*. .+####*=.                 ",
                "        .*##+. -**##*  -##*==###=   =######*=:.             ",
                "       :***= .*####*.  =##: .##+.    -*########+-.          ",
                "      :***:  .*###*.   +#+  +#-       .*#########*=.        ",
                "     :**+.    -###+.  .*#- .#*: -==.   .=*#****++=-.        ",
                "    :**=.     =####*. :**  :#######-                        ",
                "   .**-    =+*#####=  -*:   :-===-:.                        ",
                "    :.     :=*####+                                         ",
                "            :*####*   :++****###*=.                         ",
                "          :+*#####*:  :+++++######*=                        ",
                "         :***######=  ..    *####++=.                       ",
                "         .===+**#**- .******####:                           ",
                "              .****.  .-*#######:                           ",
                "        .      -**=     +########+-.                        ",
                "        *+:    +**.   .**#*+--*####*=:                      ",
                "        :**+==***:   .+**+:    -*####*.                     ",
                "         :******-   :***=       .+*##*+                     ",
                "          *****-  :+**=.          =**#*.                    ",
                "          ***+:  .=-:.             :+**.                    ",
                "          =-:                                               ",
                "                                                            ",
                "                                                            ")
        bai = (self.WHITE,
                "                                                       ",
                "                                                       ",
                "        -+************************************+=:      ",
                "      =###########################################:    ",
                "      *####*=:............................:-+#####+    ",
                "      *###+  .:-=========================-:  .####*    ",
                "      *###. :####*++*###############*+==+###. -###*    ",
                "      *###  +#+.   .+##+=----:::-+##+.    +#+ .%##*    ",
                "      *###  *+    :##-            .=##-   .%+ .%##*    ",
                "      *##*  *=  .+##:               .*#+. .%+  %##*    ",
                "      *##*  ** :*#*:                  -##:-#+  %##*    ",
                "      *##*  *#=##-                     :####+  %##*    ",
                "      *##*  *###:                       .*##+  %##*    ",
                "      *##*  *##:                         .##*  %##*    ",
                "      *##*  *##                           ##*  %##*    ",
                "      *##*  *##                           ##*  %##*    ",
                "      *##*  *#*                           ##*  %##*    ",
                "      *##*  *#*                           ##*  %##*    ",
                "      +##+  *##                           ##*  %##*    ",
                "      +##+  *##                           ##*  %##*    ",
                "      +##+  *##                           ##*  %##*    ",
                "      +##*  *##                           ##*  %##*    ",
                "      +##*  *##                           ##*  %##*    ",
                "      +##*  *##=                         .##*  %##*    ",
                "      +##*  *###=                       .+##*  %##*    ",
                "      +##*  *#*##+                    .-##*#*  %##*    ",
                "      +##*  *%.:*#*.                 -##*.-#*  %##+    ",
                "      +##*  *#  .+##:               -##=  :%*  %##+    ",
                "      +##*  *#    :*#=             -##:   :%* .%##+    ",
                "      +###  +#=    .+#*------:::-=*#+.   .+#+ .%##+    ",
                "      +###. .###*++**###############*++++##*. =###+    ",
                "      +###*.  -==========================-:  -####+    ",
                "      +#####*==---------------------------=+######=    ",
                "      :##########################################*.    ",
                "       .=+*************************************+-      ",
                "                                                         ")
        print(self.RESET)
        try:
            terminal_width = os.get_terminal_size().columns
        except OSError:
            terminal_width = 180  # Default width

        content_width = 179
        padding = (terminal_width - content_width) // 2
        padding_str = " " * padding

        print(padding_str + self.RESET + "┌" + "─"* (content_width + 2) + "┐" + self.RESET)
        max_len = max(len(zhong), len(fa), len(bai))
        for i in range(1, max_len):
            line = padding_str + self.RESET + "│ "
            if i < len(zhong):
                line += f"{zhong[0]}{zhong[i]:<59}"
            else:
                line += " " * 59
            if i < len(fa):
                line += f"{fa[0]}{fa[i]:<59}"
            else:
                line += " " * 59
            if i < len(bai):
                line += f"{bai[0]}{bai[i]:<59}"
            else:
                line += " " * 59
            line += self.RESET + " │" + self.RESET
            print(line)
        print(padding_str + self.RESET + "└" + "─"* (content_width + 2) + "┘" + self.RESET)
        print(self.RESET)
        input("\n\nWelcome to the Mahjong Score Tracker. Press Enter to continue...")

    def display_main_menu(self):
        while True:
            clear_screen()
            q = [inquirer.List('action', message="Main Menu", choices=['Start New Game', 'Resume Game', 'View Player Stats', 'View Match History', 'Clear All History', 'Exit'], carousel=True)]
            a = inquirer.prompt(q, theme=self.theme)
            action = a.get('action') if a else None
            if action == 'Start New Game':
                players = self.select_players_for_game()
                if len(players) == 3: self.start_game_session(players)
            elif action == 'Resume Game': self.resume_game_session()
            elif action == 'View Player Stats': self.view_player_stats()
            elif action == 'View Match History': self.view_match_history()
            elif action == 'Clear All History': self.clear_all_history()
            elif action == 'Exit' or not a: print("Goodbye!"); self.conn.close(); break

    def clear_all_history(self):
        clear_screen()
        print("--- Clear All Match History and Stats ---")
        print(f"{self.RED}WARNING: This action is irreversible and will delete all session and transaction data.{self.RESET}")
        confirm = inquirer.prompt([inquirer.Confirm('confirm', message="Are you sure you want to proceed?", default=False)], theme=self.theme).get('confirm')

        if confirm:
            try:
                self.cursor.execute("DELETE FROM transactions")
                self.cursor.execute("DELETE FROM sessions")
                self.conn.commit()
                print(f"{self.GREEN}All match history and stats have been successfully cleared.{self.RESET}")
            except Exception as e:
                print(f"An error occurred: {e}")
                self.conn.rollback()
        else:
            print("Operation cancelled.")

        input("Press Enter to return to the main menu...")

    def game_loop(self, context):
        while self.display_match_screen(context): pass

    def display_match_screen(self, context):
        clear_screen()
        if context['current_match'] > 1:
            print("--- Previous Match Summary ---")
            self.display_transaction_table(context['session_id'], context['current_match'] - 1, context['players'])
            print("\n" + "="*40 + "\n")
        print(f"--- Current Match #{context['current_match']} ---")
        transactions = self.get_transactions_for_match(context['session_id'], context['current_match'])
        if not transactions: print("No transactions yet for this match.")
        else:
            for t in transactions: print(f"- {t['description']}")
        self.view_session_totals(context['players'], context['session_scores'])
        choices = ['Win', 'Draw', 'Gang', 'Four of a Kind (animal or clown)', 'View Session History', 'End Game Session']
        q = [inquirer.List('action', message="Action", choices=choices, carousel=True)]
        a = inquirer.prompt(q, theme=self.theme)
        action = a.get('action') if a else 'End Game Session'
        if action == 'Win':
            if self.handle_win(context): context['current_match'] += 1
        elif action == 'Draw':
            if self.handle_draw(context): context['current_match'] += 1
        elif action == 'Gang': self.handle_gang(context)
        elif action == 'Four of a Kind (animal or clown)': self.handle_four_of_a_kind(context)
        elif action == 'View Session History': self.view_match_history(context['session_id'])
        elif action == 'End Game Session': return False
        return True

    # --- Session & Player Management ---
    def start_game_session(self, players):
        session_name = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.cursor.execute("INSERT INTO sessions (name) VALUES (?)", (session_name,))
            session_id = self.cursor.lastrowid
        except Exception as e: print(f"An error occurred: {e}"); return
        context = {'session_id': session_id, 'players': players, 'current_match': 1, 'session_scores': {p[0]: 0.0 for p in players}}
        self.game_loop(context)

    def resume_game_session(self):
        clear_screen()
        self.cursor.execute("SELECT id, name, created_at FROM sessions ORDER BY created_at DESC")
        sessions = self.cursor.fetchall()
        if not sessions: print("No sessions found."); input("Press Enter..."); return
        choices = [(f"{name} ({created_at})", sid) for sid, name, created_at in sessions] + [("Delete a session...", 'delete'), ("Back", 'back')]
        choice = inquirer.prompt([inquirer.List('session', message="Select a session", choices=choices, carousel=True)], theme=self.theme).get('session')
        if choice in ['back', None]: return
        if choice == 'delete': self.handle_delete_session(); return
        session_id = choice
        self.cursor.execute("SELECT player1_id, player2_id, player3_id FROM transactions WHERE session_id = ? ORDER BY id ASC LIMIT 1", (session_id,))
        p_ids = self.cursor.fetchone()
        if not p_ids: print("This session is empty."); input("Press Enter..."); return
        players = [(pid, self.cursor.execute("SELECT name FROM players WHERE id = ?", (pid,)).fetchone()[0]) for pid in p_ids]
        session_scores, last_match = self.recalculate_session_state(session_id)
        context = {'session_id': session_id, 'players': players, 'current_match': last_match + (1 if self.is_match_finished(session_id, last_match) else 0), 'session_scores': session_scores}
        self.game_loop(context)

    def handle_delete_session(self):
        clear_screen(); print("--- Delete a Session ---")
        self.cursor.execute("SELECT id, name, created_at FROM sessions ORDER BY created_at DESC")
        sessions = self.cursor.fetchall()
        if not sessions: print("No sessions to delete."); input("Press Enter..."); return
        choices = [(f"{s[1]} ({s[2]})", s[0]) for s in sessions] + [("Back", 'back')]
        q = [inquirer.List('session_id', message="Select a session to permanently delete", choices=choices, carousel=True)]
        a = inquirer.prompt(q, theme=self.theme)
        choice = a.get('session_id')
        if choice and choice != 'back': self.delete_session(choice)

    def delete_session(self, session_id):
        session_name = self.cursor.execute("SELECT name FROM sessions WHERE id = ?", (session_id,)).fetchone()[0]
        if inquirer.prompt([inquirer.Confirm('confirm', message=f"DELETE '{session_name}'? This is permanent.", default=False)], theme=self.theme).get('confirm'):
            self.cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            self.conn.commit()
            print(f"Session '{session_name}' has been deleted.")
            input("Press Enter...")

    def get_all_players(self):
        return self.cursor.execute("SELECT id, name FROM players ORDER BY name").fetchall()

    def add_player(self, name):
        if not name.strip(): return None
        try:
            self.cursor.execute("INSERT INTO players (name) VALUES (?)", (name.strip(),))
            self.conn.commit()
            print(f"Added new player: {name.strip()}")
            return self.cursor.lastrowid, name.strip()
        except sqlite3.IntegrityError:
            print(f"Error: Player '{name.strip()}' already exists.")
            return None

    def select_players_for_game(self):
        selected_players = []
        while True:
            clear_screen()
            if len(selected_players) < 3:
                print(f"--- Select Player {len(selected_players) + 1} ---")
                if selected_players: print("Currently selected: " + ", ".join([p[1] for p in selected_players]))
                all_players = self.get_all_players()
                available_players = [p for p in all_players if p[0] not in [sp[0] for sp in selected_players]]
                choices = [(name, pid) for pid, name in available_players] + [("Add a new player", 'new'), ("Cancel Selection", 'cancel')]
                answer = inquirer.prompt([inquirer.List('player', message="Choose a player", choices=choices, carousel=True)], theme=self.theme)
                if not answer or answer['player'] == 'cancel': return []
                if answer['player'] == 'new':
                    new_name_answer = inquirer.prompt([inquirer.Text('name', message="Enter the new player's name")], theme=self.theme)
                    if new_name_answer and new_name_answer['name']:
                        new_player = self.add_player(new_name_answer['name'])
                        if new_player: selected_players.append(new_player)
                else:
                    player_id = answer['player']
                    player_name = [p[1] for p in available_players if p[0] == player_id][0]
                    selected_players.append((player_id, player_name))
            else:
                confirm_answer = inquirer.prompt([inquirer.List('action', message=f"Selected: {', '.join([p[1] for p in selected_players])}", choices=['Start Game', 'Remove a player', 'Cancel'], carousel=True)], theme=self.theme)
                action = confirm_answer.get('action')
                if action == 'Start Game': return selected_players
                elif action == 'Remove a player':
                    remove_choices = [(p[1], p[0]) for p in selected_players] + [("Back", "back")]
                    remove_answer = inquirer.prompt([inquirer.List('remove', message="Who to remove?", choices=remove_choices)], theme=self.theme)
                    if remove_answer and remove_answer['remove'] != 'back': selected_players = [p for p in selected_players if p[0] != remove_answer['remove']]
                else: return []

    # --- In-Game Action Handlers ---
    def handle_win(self, context):
        clear_screen(); print("--- Record a Win ---")
        players = context['players']
        player_choices = [(p[1], p[0]) for p in players] + [("Back", "back")]
        winner_answer = inquirer.prompt([inquirer.List('winner', message="Who won?", choices=player_choices, carousel=True)], theme=self.theme)
        if not winner_answer or winner_answer['winner'] == 'back': return False
        winner_id, winner_name = winner_answer['winner'], [p[1] for p in players if p[0] == winner_answer['winner']][0]
        losers = [p for p in players if p[0] != winner_id]
        win_cond_choices = [("Self-Touch (Zi Mo)", 'self_draw')] + [(f"From Discard by {name}", pid) for pid, name in losers] + [("Back", "back")]
        win_cond_answer = inquirer.prompt([inquirer.List('condition', message="How did they win?", choices=win_cond_choices)], theme=self.theme)
        if not win_cond_answer or win_cond_answer['condition'] == 'back': return False
        condition = win_cond_answer['condition']
        win_type = 'self_draw' if condition == 'self_draw' else 'discard'
        discarder_id = None if condition == 'self_draw' else condition
        fei_answer = inquirer.prompt([inquirer.List('fei', message=f"Fei count for {winner_name}", choices=list(range(0, 5)) + ["Back"], carousel=True)], theme=self.theme)
        if not fei_answer or fei_answer['fei'] == "Back": return False
        fei = fei_answer['fei']
        hand_types = ["Zhaplang", "Dui Dui", "Quan Tong Zi", "Ping Hu", "Quan Tong Zi Dui Dui", "Da San Yuan", "Da Si Xi", "Dirty", "Tian Hu", "Di Hu", "Back"]
        hand_answer = inquirer.prompt([inquirer.List('hand', message="Hand Type", choices=hand_types, carousel=True)], theme=self.theme)
        if not hand_answer or hand_answer['hand'] == "Back": return False
        hand_type = hand_answer['hand']
        fan, bao_id = 0, None
        is_big_hand = hand_type in ["Da San Yuan", "Da Si Xi", "Dirty", "Tian Hu", "Di Hu"]
        if is_big_hand:
            fan = 10
            if win_type == 'discard': bao_id = discarder_id
        else:
            fan_answer = inquirer.prompt([inquirer.List('fan', message=f"Fan count for {winner_name}", choices=list(range(5, 10)) + ["Back"], carousel=True)], theme=self.theme)
            if not fan_answer or fan_answer['fan'] == "Back": return False
            fan = fan_answer['fan']
        description = f"Win: {winner_name} ({hand_type}, {fan} fan, {fei} fei) type={win_type} discarder={discarder_id} bao={bao_id}"
        clear_screen()
        loser_settlement = None
        l1_id, l1_name = losers[0]
        l2_id, l2_name = losers[1]
        settlement_choices = ['No Settlement', f'{l1_name} pays {l2_name}', f'{l2_name} pays {l1_name}', "Back"]
        settlement_answer = inquirer.prompt([inquirer.List('settlement', message=f"Settle between losers ({l1_name}, {l2_name})?", choices=settlement_choices, default='No Settlement')], theme=self.theme)
        settlement_type = settlement_answer.get('settlement')
        if not settlement_answer or settlement_type == "Back": return False
        if settlement_type != 'No Settlement':
            amount_answer = inquirer.prompt([inquirer.Text('amount', message="Enter amount", validate=lambda _, x: x.replace('.','',1).isdigit())], theme=self.theme)
            if amount_answer and amount_answer['amount']:
                amount = float(amount_answer['amount'])
                payer, payee = (l1_id, l2_id) if settlement_type == f'{l1_name} pays {l2_name}' else (l2_id, l1_id)
                loser_settlement = {'payer': payer, 'payee': payee, 'amount': amount}
                description += " (loser side-bet)"
            else: return False
        deltas = self.calculate_win([p[0] for p in players], winner_id, fan, fei, win_type, discarder_id, bao_id, loser_settlement)
        self.record_and_update(context, deltas, description)
        self.display_end_of_match_summary(context)
        return True

    def handle_gang(self, context):
        clear_screen(); print("--- Record a Gang ---")
        players = context['players']
        declarer_choices = [(p[1], p[0]) for p in players] + [("Back", "back")]
        answer = inquirer.prompt([inquirer.List('declarer', message="Who declared?", choices=declarer_choices, carousel=True)], theme=self.theme)
        if not answer or answer['declarer'] == 'back': return
        declarer_id, declarer_name = answer['declarer'], [p[1] for p in players if p[0] == answer['declarer']][0]
        other_players = [p for p in players if p[0] != declarer_id]
        gang_choices = [("Self Ming Gang", 'ming_self_drawn'), ("Self An Gang", 'an_gang')] + [(f"Discard by {name}", pid) for pid, name in other_players] + [("Back", "back")]
        gang_answer = inquirer.prompt([inquirer.List('condition', message="What is the condition?", choices=gang_choices, carousel=True)], theme=self.theme)
        if not gang_answer or gang_answer['condition'] == 'back': return
        condition = gang_answer['condition']
        provider_id = None
        if condition == 'ming_self_drawn': gang_type, description = 'ming_self_drawn', f"Gang: {declarer_name} (Self Ming)"
        elif condition == 'an_gang': gang_type, description = 'an_gang', f"Gang: {declarer_name} (Self An)"
        else:
            gang_type, provider_id = 'ming_discard', condition
            provider_name = [p[1] for p in players if p[0] == provider_id][0]
            description = f"Gang: {declarer_name} from {provider_name} (Ming)"
        deltas = self.calculate_gang(declarer_id, players, gang_type, provider_id=provider_id)
        self.record_and_update(context, deltas, description)

    def handle_four_of_a_kind(self, context):
        clear_screen(); print("--- Record a Four of a Kind ---")
        players = context['players']
        declarer_choices = [(p[1], p[0]) for p in players] + [("Back", "back")]
        answer = inquirer.prompt([inquirer.List('declarer', message="Who got it?", choices=declarer_choices, carousel=True)], theme=self.theme)
        if not answer or answer['declarer'] == 'back': return
        declarer_id, declarer_name = answer['declarer'], [p[1] for p in players if p[0] == answer['declarer']][0]
        kind_choices = ['Clown', 'Animals', 'Back']
        kind_answer = inquirer.prompt([inquirer.List('kind', message="Which type?", choices=kind_choices)], theme=self.theme)
        if not kind_answer or kind_answer['kind'] == 'Back': return
        kind_type = kind_answer['kind']
        deltas = self.calculate_four_of_a_kind(declarer_id, players)
        description = f"Four of a Kind: {declarer_name} ({kind_type})"
        self.record_and_update(context, deltas, description)

    def handle_draw(self, context):
        clear_screen(); print("--- Record a Draw ---")
        players = context['players']
        questions = [inquirer.List(p[0], message=f"Fei count for {p[1]}", choices=list(range(0,5)) + ["Back"], carousel=True) for p in players]
        answers = inquirer.prompt(questions, theme=self.theme)
        if not answers or "Back" in answers.values(): return False
        fei_counts = {pid: fei for pid, fei in answers.items()}
        deltas = self.calculate_draw(players, fei_counts)
        description = f"Draw: " + ", ".join([f"{p[1]}: {fei_counts[p[0]]} fei" for p in players])
        self.record_and_update(context, deltas, description)
        self.display_end_of_match_summary(context)
        return True

    # --- Calculation, DB, and Display Helpers ---
    def record_and_update(self, context, deltas, description):
        old_scores = dict(context['session_scores'])
        old_leader_ids = set()
        if any(old_scores.values()):
            old_max_score = max(old_scores.values())
            old_leader_ids = {pid for pid, score in old_scores.items() if score == old_max_score}
        p_ids = [p[0] for p in context['players']]
        p_deltas = [deltas.get(pid, 0.0) for pid in p_ids]
        self.cursor.execute("INSERT INTO transactions (session_id, match_number, player1_id, player2_id, player3_id, player1_delta, player2_delta, player3_delta, description) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (context['session_id'], context['current_match'], p_ids[0], p_ids[1], p_ids[2], p_deltas[0], p_deltas[1], p_deltas[2], description))
        self.conn.commit()
        for pid, delta in deltas.items(): context['session_scores'][pid] += delta
        new_scores = context['session_scores']
        new_max_score = max(new_scores.values())
        new_leaders = {pid for pid, score in new_scores.items() if score == new_max_score}
        if len(new_leaders) == 1 and new_leaders != old_leader_ids:
            new_leader_id = list(new_leaders)[0]
            new_leader_name = [p[1] for p in context['players'] if p[0] == new_leader_id][0]
            print(f"\n{self.GREEN}[NEW LEADER] {new_leader_name} haha{self.RESET}")

    def display_transaction_table(self, session_id, match_number, players, running_totals=None):
        transactions = self.get_transactions_for_match(session_id, match_number)
        if not transactions: return
        p_ids = [p[0] for p in players]
        match_totals = {pid: 0.0 for pid in p_ids}

        header = f"| {'Description':<50} | {players[0][1]:^12} | {players[1][1]:^12} | {players[2][1]:^12} |"
        separator = f"+-{'-'*50}-+-{'-'*12}-+-{'-'*12}-+-{'-'*12}-+"
        print(separator)
        print(header)
        print(separator)
        for t in transactions:
            deltas = {t['player1_id']: t['player1_delta'], t['player2_id']: t['player2_delta'], t['player3_id']: t['player3_delta']}

            for pid in p_ids:
                match_totals[pid] += deltas.get(pid, 0.0)

            row_desc = t['description']
            desc_color = self.GREEN if row_desc.startswith("Win") else self.RESET
            cells = []
            for pid in p_ids:
                delta = deltas.get(pid, 0.0)
                color = self.GREEN if delta > 0 else self.RED if delta < 0 else self.RESET
                cells.append(f"{color}{f'${delta:+.2f}':^12}{self.RESET}")
            print(f"| {desc_color}{row_desc:<50.50}{self.RESET} | {cells[0]} | {cells[1]} | {cells[2]} |")

        print(separator)

        if running_totals is not None:
            label = "Session Total (End of Match)"
            totals_to_display = running_totals
        else:
            label = "Match Total"
            totals_to_display = match_totals

        total_cells = []
        for pid in p_ids:
            total = totals_to_display.get(pid, 0.0)
            color = self.GREEN if total > 0 else self.RED if total < 0 else self.RESET
            total_cells.append(f"{color}{f'${total:+.2f}':^12}{self.RESET}")

        print(f"| {label:<50} | {total_cells[0]} | {total_cells[1]} | {total_cells[2]} |")
        print(separator)

    def display_end_of_match_summary(self, context):
        clear_screen()
        print(f"--- End of Match #{context['current_match']} Summary ---")
        self.display_transaction_table(context['session_id'], context['current_match'], context['players'])
        self.view_session_totals(context['players'], context['session_scores'])
        input("\nPress Enter to start next match...")

    def view_session_totals(self, players, session_scores):
        print("\nSession Totals:")
        total_header = f"| {'Player':<20} | {'Session Total':<15} |"
        total_sep = f"+----------------------+-----------------+"
        print(total_sep)
        print(total_header)
        print(total_sep)
        for pid, name in players:
            score = session_scores.get(pid, 0.0)
            color = self.GREEN if score > 0 else self.RED if score < 0 else self.RESET
            print(f"| {name:<20} | {color}{f'${score:+.2f}':<15}{self.RESET} |")
        print(total_sep)

    def view_match_history(self, session_id=None):
        clear_screen()
        if session_id is None:
            self.cursor.execute("SELECT id, name, created_at FROM sessions ORDER BY created_at DESC")
            sessions = self.cursor.fetchall()
            if not sessions: print("No history found."); input("Press Enter..."); return
            choices = [(f"{name} ({created_at})", sid) for sid, name, created_at in sessions] + [("Back", 'back')]
            choice = inquirer.prompt([inquirer.List('session', message="Select a session to view", choices=choices)], theme=self.theme).get('session')
            if choice in ['back', None]: return
            session_id = choice

        p_ids_tuple = self.cursor.execute("SELECT player1_id, player2_id, player3_id FROM transactions WHERE session_id = ? LIMIT 1", (session_id,)).fetchone()
        if not p_ids_tuple:
            print("Session has no matches.")
            input("Press Enter...")
            return
        p_ids = list(p_ids_tuple)
        players = [(pid, self.cursor.execute("SELECT name FROM players WHERE id = ?", (pid,)).fetchone()[0]) for pid in p_ids]

        transactions = self.cursor.execute("SELECT * FROM transactions WHERE session_id = ? ORDER BY match_number ASC, id ASC", (session_id,)).fetchall()
        transactions = [dict(zip([c[0] for c in self.cursor.description], row)) for row in transactions]

        session_totals_by_match = {}
        running_scores = {pid: 0.0 for pid in p_ids}

        if transactions:
            current_match = transactions[0]['match_number']
            for t in transactions:
                if t['match_number'] != current_match:
                    session_totals_by_match[current_match] = dict(running_scores)
                    current_match = t['match_number']

                deltas = {t['player1_id']: t['player1_delta'], t['player2_id']: t['player2_delta'], t['player3_id']: t['player3_delta']}
                for pid in p_ids:
                    running_scores[pid] += deltas.get(pid, 0.0)
            session_totals_by_match[current_match] = dict(running_scores)

        all_match_numbers = sorted(session_totals_by_match.keys())
        if not all_match_numbers:
            print("Session has no matches.")
            input("Press Enter...")
            return

        page = 0
        while True:
            clear_screen()
            match_num = all_match_numbers[page]
            print(f"--- Match #{match_num} Details ---")

            self.display_transaction_table(session_id, match_num, players, running_totals=session_totals_by_match[match_num])

            print(f"\nShowing Match {page + 1} of {len(all_match_numbers)}")
            nav_choices = []
            if page < len(all_match_numbers) - 1: nav_choices.append('Next Match')
            if page > 0: nav_choices.append('Previous Match')
            nav_choices.append('Exit')
            nav_a = inquirer.prompt([inquirer.List('nav', message="Navigation", choices=nav_choices)], theme=self.theme).get('nav')
            if nav_a == 'Next Match': page += 1
            elif nav_a == 'Previous Match': page -= 1
            else: break

    def view_player_stats(self):
        clear_screen()
        print("--- All-Time Player Stats ---")
        players = self.get_all_players()
        if not players: print("No players found."); input("Press Enter..."); return
        player_stats = {p[0]: {'name': p[1], 'net_gain': 0.0, 'wins': 0, 'losses': 0, 'zimo': 0, 'discards_made_for_win': 0, 'bao': 0, 'gangs': 0, '4_of_a_kind': 0, 'matches_played': set()} for p in players}
        hand_types = ["Zhaplang", "Dui Dui", "Quan Tong Zi", "Ping Hu", "Quan Tong Zi Dui Dui", "Da San Yuan", "Da Si Xi", "Dirty", "Tian Hu", "Di Hu"]
        for pid in player_stats:
            for hand in hand_types: player_stats[pid][hand] = 0
        transactions_dicts = [dict(zip([c[0] for c in self.cursor.description], row)) for row in self.cursor.execute("SELECT * FROM transactions").fetchall()]
        for t in transactions_dicts:
            p_ids_in_tx = [t['player1_id'], t['player2_id'], t['player3_id']]
            deltas = {t['player1_id']: t['player1_delta'], t['player2_id']: t['player2_delta'], t['player3_id']: t['player3_delta']}
            session_match_id = f"{t['session_id']}-{t['match_number']}"
            for pid in p_ids_in_tx:
                if pid in player_stats:
                    player_stats[pid]['matches_played'].add(session_match_id)
                    player_stats[pid]['net_gain'] += deltas.get(pid, 0)
                    if deltas.get(pid, 0) < 0: player_stats[pid]['losses'] += 1
            if t['description'].startswith("Win:"):
                winner_name = t['description'].split(' ')[1]
                winner_id_list = [p[0] for p in players if p[1] == winner_name]
                if not winner_id_list: continue
                winner_id = winner_id_list[0]
                player_stats[winner_id]['wins'] += 1

                match = re.search(r'type=(\w+) discarder=(\w+) bao=(\w+)', t['description'])
                if match:
                    win_type, discarder_id_str, bao_id_str = match.groups()
                    if win_type == 'self_draw':
                        player_stats[winner_id]['zimo'] += 1

                    if discarder_id_str != 'None':
                        discarder_id = int(discarder_id_str)
                        if discarder_id in player_stats:
                            player_stats[discarder_id]['discards_made_for_win'] += 1

                    if bao_id_str != 'None':
                        bao_id = int(bao_id_str)
                        if bao_id in player_stats:
                            player_stats[bao_id]['bao'] += 1
                for hand in hand_types:
                    if f"({hand}," in t['description']: player_stats[winner_id][hand] += 1
            elif t['description'].startswith("Gang:"):
                declarer_name = t['description'].split(' ')[1]
                declarer_id_list = [p[0] for p in players if p[1] == declarer_name]
                if declarer_id_list: player_stats[declarer_id_list[0]]['gangs'] += 1
            elif t['description'].startswith("Four of a Kind:"):
                try:
                    declarer_name = t['description'].split(' ')[3]
                    declarer_id_list = [p[0] for p in players if p[1] == declarer_name]
                    if declarer_id_list: player_stats[declarer_id_list[0]]['4_of_a_kind'] += 1
                except IndexError: pass
        player_names = [p[1] for p in players]
        col_width = 15
        header = f"| {'Stat':<25} |" + "".join([f" {name:^{col_width}} |" for name in player_names])
        separator = f"+-{'-'*25}-+" + "".join([f"{'-'*(col_width+2)}-+" for _ in player_names])
        print(separator)
        print(header)
        print(separator)
        def print_row(stat_name, data_key):
            row_str = f"| {stat_name:<25} |"
            for p_id, _ in players:
                val = player_stats[p_id].get(data_key, 0)
                if isinstance(val, set): val = len(val)
                cell_str = f"${val:.2f}" if data_key == 'net_gain' else str(val)
                row_str += f" {cell_str:^{col_width}} |"
            print(row_str)
        print_row("Net Gain ($)", 'net_gain')
        print_row("Matches Played", 'matches_played')
        print_row("Wins", 'wins')
        print_row("Losses", 'losses')
        row_str = f"| {'Win/Loss Ratio':<25} |"
        for p_id, _ in players:
            wins = player_stats[p_id]['wins']
            losses = player_stats[p_id]['losses']
            ratio_str = f"{(wins/losses):.2f}" if losses > 0 else "inf"
            row_str += f" {ratio_str:^{col_width}} |"
        print(row_str)
        print(separator)
        print_row("Wins by Self-Touch", 'zimo')
        print_row("Discards Causing Loss", 'discards_made_for_win')
        print_row("Times Responsible for Bao", 'bao')
        print(separator)
        for hand in hand_types: print_row(f"- {hand}", hand)
        print(separator)
        print_row("Gangs Declared", 'gangs')
        print_row("Four of a Kinds", '4_of_a_kind')
        print(separator)
        input("\nPress Enter to return...")

    # --- Calculation Engine & DB Helpers ---
    def get_transactions_for_match(self, session_id, match_number):
        self.cursor.execute("SELECT * FROM transactions WHERE session_id = ? AND match_number = ? ORDER BY id ASC", (session_id, match_number))
        return [dict(zip([c[0] for c in self.cursor.description], row)) for row in self.cursor.fetchall()]

    def recalculate_session_state(self, session_id):
        self.cursor.execute("SELECT * FROM transactions WHERE session_id = ? ORDER BY id ASC", (session_id,))
        transactions = [dict(zip([c[0] for c in self.cursor.description], row)) for row in self.cursor.fetchall()]
        if not transactions: return {}, 0
        p_ids = [transactions[0]['player1_id'], transactions[0]['player2_id'], transactions[0]['player3_id']]
        scores = {pid: 0.0 for pid in p_ids}
        last_match = 0
        for t in transactions:
            for i in range(1, 4): scores[t[f'player{i}_id']] += t[f'player{i}_delta']
            last_match = t['match_number']
        return scores, last_match

    def is_match_finished(self, session_id, match_number):
        return bool(self.cursor.execute("SELECT 1 FROM transactions WHERE session_id = ? AND match_number = ? AND (description LIKE 'Win:%' OR description LIKE 'Draw:%')", (session_id, match_number)).fetchone())

    def calculate_four_of_a_kind(self, declarer_id, player_ids):
        deltas = {pid[0]: -1.0 for pid in player_ids}
        deltas[declarer_id] = 2.0
        return deltas

    def calculate_gang(self, declarer_id, player_ids, gang_type, provider_id=None):
        deltas = {pid[0]: 0.0 for pid in player_ids}
        if gang_type == 'ming_self_drawn':
            deltas[declarer_id] = 1.0
            for pid, _ in player_ids:
                if pid != declarer_id: deltas[pid] = -0.5
        elif gang_type == 'ming_discard':
            deltas[declarer_id], deltas[provider_id] = 1.0, -1.0
        elif gang_type == 'an_gang':
            deltas[declarer_id] = 2.0
            for pid, _ in player_ids:
                if pid != declarer_id: deltas[pid] = -1.0
        return deltas

    def calculate_win(self, player_ids, winner_id, fan, fei, win_type, discarder_id=None, bao_id=None, loser_settlement=None):
        deltas = {pid: 0.0 for pid in player_ids}
        fan_value, fei_value = 0.1, 0.5
        fei_payment = fei * fei_value
        losers_ids = [pid for pid in player_ids if pid != winner_id]
        if bao_id:
            base_payment = (fan * fan_value * 8) + (fei_payment * 2)
            deltas[winner_id], deltas[bao_id] = base_payment, -base_payment
        elif win_type == 'self_draw':
            multiplier = 4 if fan >= 10 else 2
            payment_per_loser = (fan * fan_value * multiplier) + fei_payment
            deltas[winner_id] = payment_per_loser * 2
            for loser_id in losers_ids: deltas[loser_id] = -payment_per_loser
        elif win_type == 'discard':
            mult_discarder, mult_other = (4, 2) if fan >= 10 else (2, 1)
            discarder_payment = (fan * fan_value * mult_discarder) + fei_payment
            other_loser_payment = (fan * fan_value * mult_other) + fei_payment
            deltas[winner_id] = discarder_payment + other_loser_payment
            deltas[discarder_id] = -discarder_payment
            other_loser_id = [pid for pid in losers_ids if pid != discarder_id][0]
            deltas[other_loser_id] = -other_loser_payment
        if loser_settlement:
            deltas[loser_settlement['payer']] -= loser_settlement['amount']
            deltas[loser_settlement['payee']] += loser_settlement['amount']
        return deltas

    def calculate_draw(self, players, fei_counts):
        deltas = {p[0]: 0.0 for p in players}
        player_ids = [p[0] for p in players]
        for i in range(len(player_ids)):
            for j in range(i + 1, len(player_ids)):
                p1_id, p2_id = player_ids[i], player_ids[j]
                p1_fei, p2_fei = fei_counts.get(p1_id, 0), fei_counts.get(p2_id, 0)
                if p1_fei != p2_fei:
                    payment = abs(p1_fei - p2_fei) * 0.5
                    if p1_fei > p2_fei: deltas[p1_id] += payment; deltas[p2_id] -= payment
                    else: deltas[p2_id] += payment; deltas[p1_id] -= payment
        return deltas

if __name__ == "__main__":
    setup_database()
    app = MahjongTracker()
    app.run()
