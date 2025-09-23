# CLI Mahjong Tracker

![Splash Screen](assets/splash_screen.png)

Mahjong Kuantan-style is a tracker for a 3-people mahjong played at our home. It serves as a replacement for our current excel file to track the wins/losses by each player throughout the game session. To justify the time I had spent on the project, I will be highlighting a few perks that we enjoy in CLI Mahjong Tracker as compared to tracking on excel.
Enhancements as below:
  1. Persisted data - the program tracks the matches and sessions data in a lightweight SQLite which allows for retrieval of past sessions, allowing user to "resume" or "delete". The persisted data also allows for additional analysis on past datas to tabulate into table of statistics for a small tease and laugh session among user and friends.
  2. Navigation improvement - all navigations within the program can be completed with arrow keys + "return" key.
  3. No calculations - Mental math is fairly important during excel tracking, "fan" and "fei" and winning hand had to be computed in the matter of seconds in order not to affect the game flow. With the program, now everyone can watch while the user navigate, choosing the winner, the number of "fan", the number of "fei". Calculate the nett payout between the losers. Well, tradeoff appears everywhere when we wants additional functionality.
  4. It has a nice intro splash screen with colored ascii characters as above.

## Installation
### Requirements
- Python 3.10+
- `pip` or `pip3`
- SQLite (usually pre-installed on most systems)

### Clone the repository
```bash
git clone https://github.com/lucasnyc/mahjong-kuantan-style
cd mahjong-kuantan-style
python3 mahjong_tracker.py
