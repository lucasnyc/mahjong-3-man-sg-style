
import sqlite3
import os
import platform
from datetime import datetime
import inquirer
from inquirer import themes

DB_FILE = "mahjong_scores.db"

def clear_screen():
    """Clears the terminal screen."""
    command = 'cls' if platform.system() == "Windows" else 'clear'
    os.system(command)

def setup_database():
    """Initializes the database and creates tables if they don't exist."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS players (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE)")
    cursor.execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("""CREATE TABLE IF NOT EXISTS rounds (
        id INTEGER PRIMARY KEY, 
        session_id INTEGER, 
        player1_id INTEGER, player2_id INTEGER, player3_id INTEGER, 
        player1_delta REAL, player2_delta REAL, player3_delta REAL, 
        description TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
        FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE, 
        FOREIGN KEY (player1_id) REFERENCES players (id),
        FOREIGN KEY (player2_id) REFERENCES players (id),
        FOREIGN KEY (player3_id) REFERENCES players (id))
    """)
    cursor.execute("PRAGMA foreign_keys = ON;")
    conn.commit()
    conn.close()

class MahjongTracker:
    def __init__(self):
        self.conn = sqlite3.connect(DB_FILE)
        self.cursor = self.conn.cursor()
        self.theme = themes.GreenPassion()

    def run(self):
        clear_screen()
        print("Welcome to the Mahjong Score Tracker!")
        self.display_main_menu()

    # --- Player Management ---
    def get_all_players(self):
        self.cursor.execute("SELECT id, name FROM players ORDER BY name")
        return self.cursor.fetchall()

    def add_player(self, name):
        if not name.strip(): return None
        try:
            self.cursor.execute("INSERT INTO players (name) VALUES (?)", (name.strip(),))
            self.conn.commit()
            return self.cursor.lastrowid, name.strip()
        except: return None

    def select_players_for_game(self):
        selected_players = []
        while True:
            clear_screen()
            if len(selected_players) < 3:
                print(f"--- Select Player {len(selected_players) + 1} ---")
                if selected_players:
                    print("Currently selected: " + ", ".join([p[1] for p in selected_players]))
                
                all_players = self.get_all_players()
                available_players = [p for p in all_players if p[0] not in [sp[0] for sp in selected_players]]
                
                choices = [(name, pid) for pid, name in available_players]
                
                choices.append(("Add a new player", 'new'))
                
                questions = [inquirer.List('player', message="Choose a player", choices=choices, carousel=True)]
                answer = inquirer.prompt(questions, theme=self.theme)

                if not answer: return []

                if answer['player'] == 'new':
                    new_name_q = [inquirer.Text('name', message="Enter the new player's name")]
                    new_name_answer = inquirer.prompt(new_name_q, theme=self.theme)
                    if new_name_answer and new_name_answer['name']: 
                        new_player = self.add_player(new_name_answer['name'])
                        if new_player: selected_players.append(new_player)
                else:
                    player_id = answer['player']
                    player_name = [p[1] for p in available_players if p[0] == player_id][0]
                    selected_players.append((player_id, player_name))
            else:
                confirm_q = [
                    inquirer.List('action', 
                                  message=f"Selected: {', '.join([p[1] for p in selected_players])}", 
                                  choices=['Start Game', 'Remove a player', 'Cancel'], carousel=True)
                ]
                confirm_answer = inquirer.prompt(confirm_q, theme=self.theme)
                action = confirm_answer.get('action')

                if action == 'Start Game': return selected_players
                elif action == 'Remove a player':
                    remove_q = [inquirer.List('remove', message="Who to remove?", choices=[(p[1], p[0]) for p in selected_players])]
                    remove_answer = inquirer.prompt(remove_q, theme=self.theme)
                    if remove_answer: selected_players = [p for p in selected_players if p[0] != remove_answer['remove']]
                else: return []

    # --- Game Session Management ---
    def start_game_session(self, players):
        session_name = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.cursor.execute("INSERT INTO sessions (name) VALUES (?)", (session_name,))
            session_id = self.cursor.lastrowid
            print(f"\nStarting new session: '{session_name}'")
        except Exception as e: print(f"An error occurred: {e}"); return
        session_scores = {p[0]: 0.0 for p in players}
        self.record_transaction(session_id, players, {}, "Session Started")
        while self.display_round_menu(session_id, players, session_scores): pass
    
    def record_transaction(self, session_id, players, deltas, description):
        p_ids = [p[0] for p in players]
        p_deltas = [deltas.get(pid, 0.0) for pid in p_ids]
        self.cursor.execute("INSERT INTO rounds (session_id, player1_id, player2_id, player3_id, player1_delta, player2_delta, player3_delta, description) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (session_id, p_ids[0], p_ids[1], p_ids[2], p_deltas[0], p_deltas[1], p_deltas[2], description))
        self.conn.commit()

    def delete_sessions(self, session_ids):
        if not inquirer.prompt([inquirer.Confirm('confirm', message=f"Really delete {len(session_ids)} session(s)? This is permanent.", default=False)], theme=self.theme).get('confirm'): return
        self.cursor.executemany("DELETE FROM sessions WHERE id = ?", [(sid,) for sid in session_ids])
        self.conn.commit()
        print(f"Deleted {len(session_ids)} session(s).")

    # --- Calculation Engine ---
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

    def calculate_win(self, player_ids, winner_id, fan, fei, win_type, discarder_id=None, bao_id=None, loser_hands=None):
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
        
        if loser_hands:
            l1_id, l2_id = losers_ids[0], losers_ids[1]
            l1_fan, l1_fei = loser_hands[l1_id]['fan'], loser_hands[l1_id]['fei']
            l2_fan, l2_fei = loser_hands[l2_id]['fan'], loser_hands[l2_id]['fei']
            
            l1_val = (l1_fan * fan_value + l1_fei * fei_value) if l1_fan >= 5 else (l1_fei * fei_value)
            l2_val = (l2_fan * fan_value + l2_fei * fei_value) if l2_fan >= 5 else (l2_fei * fei_value)

            if l1_val > l2_val:
                diff = l1_val - l2_val
                deltas[l1_id] += diff
                deltas[l2_id] -= diff
            elif l2_val > l1_val:
                diff = l2_val - l1_val
                deltas[l2_id] += diff
                deltas[l1_id] -= diff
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

    # --- Stats and Resume ---
    def view_player_stats(self):
        clear_screen()
        print("--- All-Time Player Stats ---")
        players = self.get_all_players()
        if not players: print("No players found."); return
        for pid, name in players:
            stats = self.get_stats_for_player(pid)
            print(f"\n--- Stats for {name} ---")
            print(f"  Total Net Gain/Loss: ${stats['net_gain']:.2f}")
            print(f"  Sessions Played: {stats['sessions']}")
            print(f"  Total Wins: {stats['wins']}")
            print(f"  Win Rate: {stats['win_rate']:.1f}%")
        input("\nPress Enter to return...")

    def get_stats_for_player(self, player_id):
        self.cursor.execute("SELECT SUM(CASE WHEN player1_id = ? THEN player1_delta WHEN player2_id = ? THEN player2_delta WHEN player3_id = ? THEN player3_delta ELSE 0 END) FROM rounds", (player_id,)*3)
        net_gain = self.cursor.fetchone()[0] or 0.0
        self.cursor.execute("SELECT COUNT(DISTINCT session_id) FROM rounds WHERE ? IN (player1_id, player2_id, player3_id)", (player_id,))
        sessions_played = self.cursor.fetchone()[0] or 0
        self.cursor.execute("SELECT COUNT(*) FROM rounds WHERE ((player1_id = ? AND player1_delta > 0) OR (player2_id = ? AND player2_delta > 0) OR (player3_id = ? AND player3_delta > 0)) AND description LIKE 'Win:%'", (player_id,)*3)
        wins = self.cursor.fetchone()[0] or 0
        self.cursor.execute("SELECT COUNT(*) FROM rounds WHERE ? IN (player1_id, player2_id, player3_id)", (player_id,))
        total_rounds = self.cursor.fetchone()[0] or 0
        win_rate = (wins / total_rounds) * 100 if total_rounds > 0 else 0
        return {"net_gain": net_gain, "sessions": sessions_played, "wins": wins, "win_rate": win_rate}

    def resume_game_session(self):
        clear_screen()
        self.cursor.execute("SELECT id, name, created_at FROM sessions ORDER BY created_at DESC")
        sessions = self.cursor.fetchall()
        if not sessions: print("No sessions found."); input("Press Enter to return..."); return
        
        choices = [(f"{name} ({created_at})", sid) for sid, name, created_at in sessions]
        choices.extend([("Delete a session...", 'delete'), ("Back to Main Menu", 'back')])

        questions = [inquirer.List('session', message="Select a session to resume", choices=choices, carousel=True)]
        answer = inquirer.prompt(questions, theme=self.theme)
        choice = answer.get('session')

        if choice == 'back' or not choice: return
        if choice == 'delete': self.handle_delete_session(); return

        session_id = choice
        self.cursor.execute("SELECT player1_id, player2_id, player3_id FROM rounds WHERE session_id = ? ORDER BY created_at ASC LIMIT 1", (session_id,))
        p_ids = self.cursor.fetchone()
        if not p_ids: print("Session has no rounds."); return
        players = [(pid, self.cursor.execute("SELECT name FROM players WHERE id = ?", (pid,)).fetchone()[0]) for pid in p_ids]
        scores = self.recalculate_session_scores(session_id, p_ids)
        while self.display_round_menu(session_id, players, scores): pass

    def handle_delete_session(self):
        self.cursor.execute("SELECT id, name, created_at FROM sessions ORDER BY created_at DESC")
        sessions = self.cursor.fetchall()
        if not sessions: return
        
        questions = [inquirer.Checkbox('delete_sessions', message="Select sessions to DELETE (space to select, enter to confirm)", choices=[(f"{name} ({created_at})", sid) for sid, name, created_at in sessions])]
        answers = inquirer.prompt(questions, theme=self.theme)
        if answers and answers['delete_sessions']: self.delete_sessions(answers['delete_sessions'])
        input("Press Enter to return...")

    def recalculate_session_scores(self, session_id, p_ids):
        scores = {pid: 0.0 for pid in p_ids}
        self.cursor.execute("SELECT player1_id, player1_delta, player2_id, player2_delta, player3_id, player3_delta FROM rounds WHERE session_id = ?", (session_id,))
        for r in self.cursor.fetchall(): scores[r[0]] += r[1]; scores[r[2]] += r[3]; scores[r[4]] += r[5]
        return scores

    # --- CLI Interface ---
    def display_main_menu(self):
        while True:
            clear_screen()
            questions = [inquirer.List('action', message="Main Menu", choices=['Start New Game', 'Resume Game', 'View Player Stats', 'Exit'], carousel=True)]
            answer = inquirer.prompt(questions, theme=self.theme)
            action = answer.get('action') if answer else None

            if action == 'Start New Game':
                players = self.select_players_for_game()
                if len(players) == 3: self.start_game_session(players)
            elif action == 'Resume Game': self.resume_game_session()
            elif action == 'View Player Stats': self.view_player_stats()
            elif action == 'Exit' or not action: print("Goodbye!"); self.conn.close(); break

    def display_round_menu(self, session_id, players, session_scores):
        clear_screen()
        self.view_session_totals(players, session_scores)
        questions = [inquirer.List('action', message="In-Game Menu", choices=['Record a Win', 'Record a Draw', 'Record a Gang Payment', 'End Game Session'], carousel=True)]
        answer = inquirer.prompt(questions, theme=self.theme)
        action = answer.get('action') if answer else None

        if action == 'Record a Win': self.handle_win_scenario(session_id, players, session_scores)
        elif action == 'Record a Draw': self.handle_draw_scenario(session_id, players, session_scores)
        elif action == 'Record a Gang Payment': self.handle_gang_payment(session_id, players, session_scores)
        elif action == 'End Game Session' or not action: return False
        return True

    def handle_draw_scenario(self, session_id, players, session_scores):
        clear_screen(); print("--- Record a Draw ---")
        questions = [inquirer.Text(p[0], message=f"Enter fei count for {p[1]} (0-4)", validate=lambda _, x: 0 <= int(x) <= 4 if x.isdigit() else False) for p in players]
        answers = inquirer.prompt(questions, theme=self.theme)
        if not answers: return
        fei_counts = {pid: int(fei) for pid, fei in answers.items()}
        deltas = self.calculate_draw(players, fei_counts)
        description = f"Draw: " + ", ".join([f"{p[1]}: {fei_counts[p[0]]} fei" for p in players])
        self.record_transaction(session_id, players, deltas, description)
        for pid, delta in deltas.items(): session_scores[pid] += delta

    def handle_win_scenario(self, session_id, players, session_scores):
        clear_screen(); print("--- Record a Win ---")
        player_choices = [(p[1], p[0]) for p in players]
        questions = [inquirer.List('winner', message="Who won?", choices=player_choices, carousel=True)]
        answer = inquirer.prompt(questions, theme=self.theme)
        if not answer: return
        winner_id, winner_name = answer['winner'], [p[1] for p in players if p[0] == answer['winner']][0]
        
        num_questions = [
            inquirer.List('fan', message=f"Fan count for {winner_name}", choices=list(range(5, 11)), carousel=True),
            inquirer.List('fei', message=f"Fei count for {winner_name}", choices=list(range(0, 5)), carousel=True)
        ]
        num_answers = inquirer.prompt(num_questions, theme=self.theme)
        if not num_answers: return
        fan, fei = num_answers['fan'], num_answers['fei']

        win_type, discarder_id, bao_id, loser_hands = None, None, None, None
        description = f"Win: {winner_name} ({fan} fan, {fei} fei)"

        if fan >= 10:
            if inquirer.prompt([inquirer.Confirm('is_bao', message="Is this a 'Bao'?", default=False)], theme=self.theme).get('is_bao'):
                bao_choices = [(p[1], p[0]) for p in players if p[0] != winner_id]
                bao_q = [inquirer.List('bao_player', message="Who is responsible?", choices=bao_choices)]
                bao_answer = inquirer.prompt(bao_q, theme=self.theme)
                if not bao_answer: return
                bao_id, bao_name = bao_answer['bao_player'], [p[1] for p in players if p[0] == bao_answer['bao_player']][0]
                description += f" (Bao by {bao_name})"
        
        if not bao_id:
            win_type_q = [inquirer.List('win_type', message="Win type", choices=['Self-Draw', 'From Discard'])]
            win_type_answer = inquirer.prompt(win_type_q, theme=self.theme)
            if not win_type_answer: return
            
            if win_type_answer['win_type'] == 'Self-Draw':
                win_type, description = 'self_draw', description + " (Self-Draw)"
            else:
                win_type = 'discard'
                discarder_choices = [(p[1], p[0]) for p in players if p[0] != winner_id]
                discarder_q = [inquirer.List('discarder', message="Who discarded?", choices=discarder_choices)]
                discarder_answer = inquirer.prompt(discarder_q, theme=self.theme)
                if not discarder_answer: return
                discarder_id, discarder_name = discarder_answer['discarder'] , [p[1] for p in players if p[0] == discarder_answer['discarder']][0]
                description += f" (from {discarder_name})"

        losers = [p for p in players if p[0] != winner_id]
        if inquirer.prompt([inquirer.Confirm('calc_losers', message="Calculate hands for the two losers?", default=False)], theme=self.theme).get('calc_losers'):
            loser_hands = {}
            loser_questions = []
            for loser_id, loser_name in losers:
                loser_questions.append(inquirer.List(f"{loser_id}_fan", message=f"Fan for {loser_name}", choices=list(range(0, 11)), default=0, carousel=True))
                loser_questions.append(inquirer.List(f"{loser_id}_fei", message=f"Fei for {loser_name}", choices=list(range(0, 5)), default=0, carousel=True))
            
            loser_answers = inquirer.prompt(loser_questions, theme=self.theme)
            if loser_answers:
                for loser_id, _ in losers:
                    loser_hands[loser_id] = {
                        'fan': loser_answers[f"{loser_id}_fan"],
                        'fei': loser_answers[f"{loser_id}_fei"]
                    }
                description += " (losers calculated)"

        p_ids = [p[0] for p in players]
        deltas = self.calculate_win(p_ids, winner_id, fan, fei, win_type, discarder_id, bao_id, loser_hands)
        self.record_transaction(session_id, players, deltas, description)
        for pid, delta in deltas.items(): session_scores[pid] += delta

    def handle_gang_payment(self, session_id, players, session_scores):
        clear_screen(); print("--- Record a 'Gang' ---")
        q = [inquirer.List('declarer', message="Who declared?", choices=[(p[1], p[0]) for p in players])]
        answer = inquirer.prompt(q, theme=self.theme)
        if not answer: return
        declarer_id, declarer_name = answer['declarer'], [p[1] for p in players if p[0] == answer['declarer']][0]

        gang_q = [inquirer.List('gang_type', message="Type of gang", choices=[('Ming (Self-Drawn)', 'ming_self_drawn'), ('Ming (From Discard)', 'ming_discard'), ('An (Concealed)', 'an_gang')])]
        gang_answer = inquirer.prompt(gang_q, theme=self.theme)
        if not gang_answer: return
        gang_type = gang_answer['gang_type']

        deltas, description = {}, ""
        if gang_type == 'ming_self_drawn':
            deltas = self.calculate_gang(declarer_id, players, gang_type)
            description = f"Gang: {declarer_name} (Ming, Self-Drawn)"
        elif gang_type == 'ming_discard':
            provider_q = [inquirer.List('provider', message="Who provided?", choices=[(p[1], p[0]) for p in players if p[0] != declarer_id])]
            provider_answer = inquirer.prompt(provider_q, theme=self.theme)
            if not provider_answer: return
            provider_id, provider_name = provider_answer['provider'], [p[1] for p in players if p[0] == provider_answer['provider']][0]
            deltas = self.calculate_gang(declarer_id, players, gang_type, provider_id=provider_id)
            description = f"Gang: {declarer_name} from {provider_name} (Ming)"
        elif gang_type == 'an_gang':
            deltas = self.calculate_gang(declarer_id, players, gang_type)
            description = f"Gang: {declarer_name} (An Gang)"
        
        self.record_transaction(session_id, players, deltas, description)
        for pid, delta in deltas.items(): session_scores[pid] += delta

    def view_session_totals(self, players, session_scores):
        print("\nCurrent Session Totals:")
        for pid, name in players:
            score = session_scores.get(pid, 0.0)
            print(f"- {name}: ${score:.2f}")

if __name__ == "__main__":
    if not os.path.exists(DB_FILE):
        print("First time setup: Creating database...")
        setup_database()
    
    app = MahjongTracker()
    app.run()
