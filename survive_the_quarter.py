# =====================================================================================
# SURVIVE THE QUARTER - Croissant Rocket
# First and last name: FIRST_NAME LAST_NAME
# Group: A   (my scenario file is scenarios_A.csv)
# Status: complete, everything in the brief works. Nothing is missing.
# =====================================================================================
#
# 1. WHAT GOES IN?
#    The file scenarios_A.csv, read with the csv module.
#    - Separator: a comma. A text that contains a comma or quotation marks is put between
#      double quotes, and a quotation mark inside a text is written twice (""). So I
#      cannot just cut each line at the commas: csv.DictReader does it properly.
#    - The first line is a header with 14 columns:
#        ID                                     number of the situation (1 to 30, mine 31 to 33)
#        Scenario                               the situation of the day
#        OptionA, OptionB, OptionC              the text of the three choices
#        BudgetA, BudgetB, BudgetC              money won or lost with each choice
#        ReputationA, ReputationB, ReputationC  reputation won or lost with each choice
#        FeedbackA, FeedbackB, FeedbackC        the sentence shown after each choice
#    - Numbers: whole numbers written as text, with a minus sign when negative, no plus
#      sign, no thousands separator and no "EUR" (-800, 0, 1500, 15). I convert them with
#      int() before computing anything.
#    - Impact of option B: everything is on the same line, in the columns that end with B
#      (OptionB, BudgetB, ReputationB, FeedbackB).
#
# 2. WHAT HAPPENS? (one day, in order)
#    - Show the day number, the budget and the reputation.
#    - Show the situation and the options A, B and C.
#    - If today is the "algorithm day" (my feature), warn the player.
#    - Ask A, B or C, and ask again until the answer is valid (a, b and c work too).
#    - Unpack the chosen option: (text, budget change, reputation change, feedback).
#    - On the algorithm day, double the reputation change.
#    - Apply it: budget, reputation = apply_choice(...). Reputation stops at 100.
#    - Show the feedback line and the two changes.
#    - Add the day to the history (one tuple per day).
#    - If the budget or the reputation is 0 or less: game over, the loop stops at once.
#
# 3. WHAT COMES OUT?
#    On screen: either "You are fired" with the reason (budget, reputation or both) and
#    the day it happened, or "Quarter survived!" with the budget left, the reputation, the
#    score (reputation + budget // 200) and the title (Eternal Intern, Growth Hacker, CMO
#    Material or Viral Legend). Then the best and the worst move of the game: the days
#    with the biggest and the smallest reputation change.
#    In results.csv, one new line per game: name, budget, reputation, title, date.
#    Example:  Lea,6350,100,CMO Material,2026-11-30
#
# 4. WHAT COULD GO WRONG?
#    - The player types something else than A, B or C (d, 1, an empty line...): the
#      program says "Please type A, B or C" and asks again. Lower case is accepted.
#    - A gauge goes to 0 or below: the game stops that same day and says which gauge got
#      me fired. Reputation can never go above 100.
#    - scenarios_A.csv is missing, or not in the folder the game runs from: a clear
#      message, no crash.
#    - A line of the file is broken (for example a letter typed in a number column when
#      I add my own scenarios): that line is skipped with a warning, the others are played.
#    - The file has fewer than 10 usable situations: the game plays as many as there are.
#    - The name is empty: the program asks again.
#    - The player presses Ctrl+C or Ctrl+D: the game says goodbye and stops cleanly
#      (that game is not saved).
#    - results.csv does not exist yet: it is created with a header line. If it cannot be
#      written (open in Excel, for example), the game says so instead of crashing.
#
# MY FEATURE: b) The algorithm.
#    On one random day, the reputation change of my choice is doubled, for better or for
#    worse. The game warns the player that day before they choose, so it becomes a real
#    decision: play it safe, or go for the big win. I chose it because it is the most
#    "digital marketing" of the four: on social media the algorithm can push one post to
#    millions of people, or push your worst mistake, and you never know which day.
# =====================================================================================

import csv
import os
import random
import sys
from datetime import date

# The rules in numbers, from the brief. Changing a rule means changing one line here.
SCENARIO_FILE = "scenarios_A.csv"
RESULTS_FILE = "results.csv"
START_BUDGET = 10000
START_REPUTATION = 50
MAX_REPUTATION = 100
DAYS = 10


# Ask the player something and return the answer without spaces around it.
# Ctrl+C or Ctrl+D would make input() crash: here the game says goodbye and stops.
def ask_player(question):
    try:
        return input(question).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nGame interrupted. See you next quarter!")
        sys.exit()


# Ask for the player's name until it is not empty.
def ask_name():
    name = ask_player("Your name: ")
    while name == "":
        name = ask_player("Please type your name: ")
    return name


# Read every situation of the scenario file. Each option is stored as a tuple
# (text, budget_change, reputation_change, feedback), and the three options of one
# situation go in a dictionary whose keys are "A", "B" and "C".
# "utf-8-sig" also reads the file if Excel added an invisible mark at its start.
def load_scenarios(filename):
    scenarios = []
    with open(filename, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            # A line with a missing column is skipped.
            if None in row.values():
                print(f"Warning: line {reader.line_num} of {filename} has missing columns, I skip it.")
                continue
            # int() fails on a badly written number, and a wrong header gives a KeyError:
            # in both cases the line is skipped instead of crashing the game.
            try:
                options = {}
                for letter in ["A", "B", "C"]:
                    option = (row["Option" + letter], int(row["Budget" + letter]),
                              int(row["Reputation" + letter]), row["Feedback" + letter])
                    options[letter] = option
                scenarios.append({"situation": row["Scenario"], "options": options})
            except (KeyError, ValueError):
                print(f"Warning: line {reader.line_num} of {filename} is broken, I skip it.")
    return scenarios


# Show the day number, both gauges, the situation and the three options.
def show_day(day, budget, reputation, scenario):
    print()
    print(f"--- Day {day} ---")
    print(f"[Budget: {budget} EUR | Reputation: {reputation}/{MAX_REPUTATION}]")
    print(scenario["situation"])
    for letter in ["A", "B", "C"]:
        option_text = scenario["options"][letter][0]
        print(f"  {letter}: {option_text}")


# Ask for A, B or C until the answer is valid, and return it as a capital letter.
def ask_choice():
    choice = ask_player("Your choice (A, B or C): ").upper()
    while choice not in ["A", "B", "C"]:
        choice = ask_player("Please type A, B or C: ").upper()
    return choice


# Apply the impact of a choice and return the new gauges as a tuple (budget, reputation).
# The reputation can never go above 100.
def apply_choice(budget, reputation, budget_change, reputation_change):
    new_budget = budget + budget_change
    new_reputation = min(reputation + reputation_change, MAX_REPUTATION)
    return new_budget, new_reputation


# Compute the final score of a player who survived: reputation + budget // 200.
def compute_score(budget, reputation):
    return reputation + budget // 200


# Turn the final gauges into a title, following the table of the brief.
def get_title(budget, reputation):
    if budget <= 0 or reputation <= 0:
        return "Fired"
    score = compute_score(budget, reputation)
    if score < 95:
        return "Eternal Intern"
    elif score < 120:
        return "Growth Hacker"
    elif score < 140:
        return "CMO Material"
    else:
        return "Viral Legend"


# Say which gauge got the player fired (or both).
def explain_firing(budget, reputation):
    if budget <= 0 and reputation <= 0:
        return f"your budget fell to {budget} EUR and your reputation to {reputation}/100"
    elif budget <= 0:
        return f"your budget fell to {budget} EUR"
    else:
        return f"your reputation fell to {reputation}/100"


# Find the best and the worst move in the history. Each day is a tuple that starts with
# the reputation change, and Python compares tuples element by element starting with the
# first, so max() gives the day with the biggest reputation change and min() the smallest.
# If two days have the same reputation change, the budget change (second element) decides.
def find_best_and_worst_move(history):
    return max(history), min(history)


# Describe one move of the history for the end screen, like: day 4, "Pay the cat" (+20)
def describe_move(move):
    reputation_change, budget_change, day, text = move
    return f'day {day}, "{text}" ({reputation_change:+d})'


# Add one line to results.csv: name, budget, reputation, title, date.
# A new (or empty) file gets a header line first.
def save_result(name, budget, reputation, title):
    new_file = not os.path.exists(RESULTS_FILE) or os.path.getsize(RESULTS_FILE) == 0
    try:
        with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if new_file:
                writer.writerow(["name", "budget", "reputation", "title", "date"])
            writer.writerow([name, budget, reputation, title, date.today().isoformat()])
        print("Saved in", RESULTS_FILE)
    except OSError:
        print(f"I could not write {RESULTS_FILE} (is it open in another program?). Not saved.")


# The whole game: welcome, loading, ten days, end screen, saving.
def play_game():
    print("=" * 40)
    print("SURVIVE THE QUARTER - Croissant Rocket")
    print("=" * 40)
    name = ask_name()

    # Load the situations. Without the file, or without any usable line, the game cannot start.
    try:
        scenarios = load_scenarios(SCENARIO_FILE)
    except FileNotFoundError:
        print(f"I cannot find {SCENARIO_FILE} in this folder: {os.getcwd()}")
        print("Put it next to survive_the_quarter.py and run the game from that folder.")
        return
    if len(scenarios) == 0:
        print(f"{SCENARIO_FILE} has no usable situation, the game cannot start.")
        return

    # Prepare the quarter: shuffle the situations, set the gauges, pick the algorithm day.
    random.shuffle(scenarios)
    days = min(DAYS, len(scenarios))
    budget = START_BUDGET
    reputation = START_REPUTATION
    history = []
    algorithm_day = random.randint(1, days)

    # One turn of the loop = one day. The loop stops at once if a gauge reaches 0.
    for day in range(1, days + 1):
        scenario = scenarios[day - 1]
        show_day(day, budget, reputation, scenario)
        if day == algorithm_day:
            print(">> The algorithm is watching you today: your reputation change counts DOUBLE.")
        choice = ask_choice()
        text, budget_change, reputation_change, feedback = scenario["options"][choice]
        if day == algorithm_day:
            reputation_change = reputation_change * 2
        budget, reputation = apply_choice(budget, reputation, budget_change, reputation_change)
        print(feedback)
        print(f"Budget {budget_change:+d} EUR, Reputation {reputation_change:+d}")
        history.append((reputation_change, budget_change, day, text))
        if budget <= 0 or reputation <= 0:
            break

    # End screen: fired (and why), or the final score and title.
    title = get_title(budget, reputation)
    print()
    print("=" * 40)
    if title == "Fired":
        print(f"You are fired on day {len(history)}: {explain_firing(budget, reputation)}.")
        print(f"Budget: {budget} EUR, reputation: {reputation}/100")
    else:
        print("Quarter survived!")
        print(f"Budget left: {budget} EUR, reputation: {reputation}/100")
        print("Final score:", compute_score(budget, reputation))
        print(f"{name}, your title: {title}")

    # Best and worst move, found in the history.
    best_move, worst_move = find_best_and_worst_move(history)
    print()
    print("Best move: ", describe_move(best_move))
    print("Worst move:", describe_move(worst_move))

    # Leave a trace of this game in results.csv.
    save_result(name, budget, reputation, title)


# Start the game when the file is run with: python survive_the_quarter.py
if __name__ == "__main__":
    play_game()
