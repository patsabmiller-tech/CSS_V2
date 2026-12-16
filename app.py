from shiny import App, reactive, render, ui
import pandas as pd
from pathlib import Path
import re


# ============================================================
# 1. FILES
# ============================================================

APP_DIR = Path(__file__).parent.resolve()

DATA_FILE = APP_DIR / "all_leagues_combined_cleaned.csv"


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Could not find {DATA_FILE}. "
            "Place all_leagues_combined_cleaned.csv "
            "in the same folder as this app."
        )

    # Load the cleaned match-level dataset
    df = pd.read_csv(DATA_FILE)

    print(f"Loaded {len(df):,} football matches")

    # CSV files do not preserve pandas datetime dtypes,
    # so Date must be converted when the app loads.
    df["Date"] = pd.to_datetime(
        df["Date"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    # Validate the columns required by the application
    required_columns = [
        "League",
        "Season",
        "Date",
        "HomeTeam",
        "AwayTeam",
        "FTHG",
        "FTAG",
        "FTR"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Clean dataset is missing required columns: "
            + ", ".join(missing_columns)
        )

    print(
        "Leagues:",
        sorted(df["League"].dropna().unique())
    )

    print(
        "Seasons:",
        sorted(df["Season"].dropna().unique())
    )

    print(
        f"Date range: "
        f"{df['Date'].min().date()} to "
        f"{df['Date'].max().date()}"
    )

    return df


df = load_data()

# When a question names no season and none is carried over from the
# conversation, the app uses the latest season in the data. If True,
# the answer says so; if False, the assumption is silent.
ANNOUNCE_DEFAULT_SEASON = True
# ============================================================
# 3. BASIC HELPERS
# ============================================================

def get_teams(data):

    if data.empty:
        return []

    return sorted(
        set(data["HomeTeam"])
        |
        set(data["AwayTeam"])
    )


ALL_TEAMS = sorted(
    set(df["HomeTeam"])
    |
    set(df["AwayTeam"])
)

ALL_LEAGUES = sorted(
    df["League"].dropna().unique()
)

ALL_SEASONS = sorted(
    df["Season"].dropna().unique()
)


# ============================================================
# 4. TEAM ALIASES
# ============================================================

TEAM_ALIASES = {
    "man utd": "Man United",
    "man united": "Man United",
    "manchester united": "Man United",

    "man city": "Man City",
    "manchester city": "Man City",

    "spurs": "Tottenham",
    "tottenham hotspur": "Tottenham",

    "bayern": "Bayern Munich",
    "bayern munich": "Bayern Munich",

    "barca": "Barcelona",

    "psg": "Paris SG",
    "paris saint germain": "Paris SG",
    "paris saint-germain": "Paris SG",

    "inter milan": "Inter",
    "ac milan": "Milan",

    "athletico madrid": "Ath Madrid",
    "atletico madrid": "Ath Madrid"
}


# ============================================================
# 5. LEAGUE ALIASES
# ============================================================

LEAGUE_ALIASES = {
    "premier league": "Premier League",
    "epl": "Premier League",

    "la liga": "La Liga",
    "spanish league": "La Liga",

    "bundesliga": "Bundesliga",

    "serie a": "Serie A",

    "ligue 1": "Le Championnat",
    "le championnat": "Le Championnat",
    "french league": "Le Championnat"
}


# ============================================================
# 6. SEASON SORTING
# ============================================================

def season_sort_key(season):

    season = str(season).strip()

    numbers = re.findall(
        r"\d+",
        season
    )

    if not numbers:
        return 0

    try:
        return int(numbers[0])

    except ValueError:
        return 0
    
def get_sorted_seasons_for_league(league):

    if not league:
        return []

    seasons = (
        df.loc[
            df["League"] == league,
            "Season"
        ]
        .dropna()
        .unique()
    )

    return sorted(
        seasons,
        key=season_sort_key,
        reverse=True
    )


def previous_season(
    league,
    current_season
):

    seasons = get_sorted_seasons_for_league(
        league
    )

    if not seasons:
        return None

    # Find current season in ordered list
    if current_season in seasons:

        index = seasons.index(
            current_season
        )

        if index + 1 < len(seasons):

            return seasons[
                index + 1
            ]

    return None


def latest_season_for_league(league):

    seasons = (
        df.loc[
            df["League"] == league,
            "Season"
        ]
        .dropna()
        .unique()
    )

    if len(seasons) == 0:
        return None

    return sorted(
        seasons,
        key=season_sort_key,
        reverse=True
    )[0]


def latest_season_for_team(team):

    team_rows = df[
        (df["HomeTeam"] == team)
        |
        (df["AwayTeam"] == team)
    ]

    seasons = (
        team_rows["Season"]
        .dropna()
        .unique()
    )

    if len(seasons) == 0:
        return None

    return sorted(
        seasons,
        key=season_sort_key,
        reverse=True
    )[0]


# ============================================================
# 7. LEAGUE TABLE
# ============================================================

def calculate_table(matches):

    if matches.empty:

        return pd.DataFrame(
            columns=[
                "Pos",
                "Team",
                "P",
                "W",
                "D",
                "L",
                "GF",
                "GA",
                "GD",
                "Pts",
                "Goals/Game"
            ]
        )

    teams = get_teams(matches)

    table = pd.DataFrame(
        {
            "Team": teams,
            "P": 0,
            "W": 0,
            "D": 0,
            "L": 0,
            "GF": 0,
            "GA": 0,
            "Pts": 0
        }
    ).set_index("Team")

    for _, row in matches.iterrows():

        home = row["HomeTeam"]
        away = row["AwayTeam"]

        hg = int(row["FTHG"])
        ag = int(row["FTAG"])

        table.loc[home, "P"] += 1
        table.loc[away, "P"] += 1

        table.loc[home, "GF"] += hg
        table.loc[home, "GA"] += ag

        table.loc[away, "GF"] += ag
        table.loc[away, "GA"] += hg

        if hg > ag:

            table.loc[home, "W"] += 1
            table.loc[away, "L"] += 1
            table.loc[home, "Pts"] += 3

        elif ag > hg:

            table.loc[away, "W"] += 1
            table.loc[home, "L"] += 1
            table.loc[away, "Pts"] += 3

        else:

            table.loc[home, "D"] += 1
            table.loc[away, "D"] += 1

            table.loc[home, "Pts"] += 1
            table.loc[away, "Pts"] += 1

    table["GD"] = (
        table["GF"]
        -
        table["GA"]
    )

    table["Goals/Game"] = (
        table["GF"]
        /
        table["P"].replace(0, pd.NA)
    ).round(2)

    table = (
        table
        .reset_index()
        .sort_values(
            ["Pts", "GD", "GF"],
            ascending=False
        )
        .reset_index(drop=True)
    )

    table.insert(
        0,
        "Pos",
        range(
            1,
            len(table) + 1
        )
    )

    return table


# ============================================================
# 8. TEAM STATS
# ============================================================

def get_team_stats(matches, team):

    team_matches = matches[
        (matches["HomeTeam"] == team)
        |
        (matches["AwayTeam"] == team)
    ].copy()

    played = len(team_matches)

    if played == 0:

        return {
            "Matches": 0,
            "Wins": 0,
            "Draws": 0,
            "Losses": 0,
            "Goals For": 0,
            "Goals Against": 0,
            "Points": 0,
            "Win Rate": 0,
            "Goals / Match": 0,
            "Points / Match": 0
        }

    wins = 0
    draws = 0
    losses = 0

    goals_for = 0
    goals_against = 0

    points = 0

    for _, row in team_matches.iterrows():

        if row["HomeTeam"] == team:

            gf = int(row["FTHG"])
            ga = int(row["FTAG"])

        else:

            gf = int(row["FTAG"])
            ga = int(row["FTHG"])

        goals_for += gf
        goals_against += ga

        if gf > ga:

            wins += 1
            points += 3

        elif gf == ga:

            draws += 1
            points += 1

        else:

            losses += 1

    return {
        "Matches": played,
        "Wins": wins,
        "Draws": draws,
        "Losses": losses,
        "Goals For": goals_for,
        "Goals Against": goals_against,
        "Points": points,

        "Win Rate": round(
            wins / played * 100,
            1
        ),

        "Goals / Match": round(
            goals_for / played,
            2
        ),

        "Points / Match": round(
            points / played,
            2
        )
    }


# ============================================================
# 9. HOME / AWAY STATS
# ============================================================

def get_home_away_stats(matches, team):

    home = matches[
        matches["HomeTeam"] == team
    ]

    away = matches[
        matches["AwayTeam"] == team
    ]

    def safe_div(
        numerator,
        denominator,
        multiplier=1
    ):

        if denominator == 0:
            return 0

        return round(
            numerator
            /
            denominator
            *
            multiplier,
            2
        )

    # HOME
    home_games = len(home)

    home_wins = int(
        (
            home["FTHG"]
            >
            home["FTAG"]
        ).sum()
    )

    home_draws = int(
        (
            home["FTHG"]
            ==
            home["FTAG"]
        ).sum()
    )

    home_losses = (
        home_games
        -
        home_wins
        -
        home_draws
    )

    home_goals = int(
        home["FTHG"].sum()
    )

    home_conceded = int(
        home["FTAG"].sum()
    )

    home_points = (
        home_wins * 3
        +
        home_draws
    )

    # AWAY
    away_games = len(away)

    away_wins = int(
        (
            away["FTAG"]
            >
            away["FTHG"]
        ).sum()
    )

    away_draws = int(
        (
            away["FTAG"]
            ==
            away["FTHG"]
        ).sum()
    )

    away_losses = (
        away_games
        -
        away_wins
        -
        away_draws
    )

    away_goals = int(
        away["FTAG"].sum()
    )

    away_conceded = int(
        away["FTHG"].sum()
    )

    away_points = (
        away_wins * 3
        +
        away_draws
    )

    return {
        "home_matches": home_games,
        "away_matches": away_games,

        "home_wins": home_wins,
        "away_wins": away_wins,

        "home_draws": home_draws,
        "away_draws": away_draws,

        "home_losses": home_losses,
        "away_losses": away_losses,

        "home_win_rate": (
            round(home_wins / home_games * 100, 1)
            if home_games else 0
        ),

        "away_win_rate": (
            round(away_wins / away_games * 100, 1)
            if away_games else 0
        ),

        "home_goals": home_goals,
        "away_goals": away_goals,

        "home_goals_per_match": safe_div(
            home_goals,
            home_games
        ),

        "away_goals_per_match": safe_div(
            away_goals,
            away_games
        ),

        "home_conceded": home_conceded,
        "away_conceded": away_conceded,

        "home_conceded_per_match": safe_div(
            home_conceded,
            home_games
        ),

        "away_conceded_per_match": safe_div(
            away_conceded,
            away_games
        ),

        "home_points": home_points,
        "away_points": away_points,

        "home_points_per_match": safe_div(
            home_points,
            home_games
        ),

        "away_points_per_match": safe_div(
            away_points,
            away_games
        )
    }


# ============================================================
# 10. ENTITY DETECTION
# ============================================================

def normalise_text(text):

    return (
        str(text)
        .lower()
        .strip()
    )


def detect_team(question):

    q = normalise_text(question)

    # Check aliases first
    for alias, actual in TEAM_ALIASES.items():

        if alias in q:

            # Only return if this actual team exists
            if actual in ALL_TEAMS:
                return actual

    # Exact team names
    teams_by_length = sorted(
        ALL_TEAMS,
        key=len,
        reverse=True
    )

    for team in teams_by_length:

        if team.lower() in q:
            return team

    return None


def detect_league(question):

    q = normalise_text(question)

    for alias, actual in LEAGUE_ALIASES.items():

        if alias in q:

            if actual in ALL_LEAGUES:
                return actual

    for league in ALL_LEAGUES:

        if league.lower() in q:
            return league

    return None


def detect_season(question):

    q = normalise_text(question)

    # Match 2024/25, 2024/2025, 2024-25, etc.
    match = re.search(
        r"\b(19\d{2}|20\d{2})\s*[/\-]\s*(\d{2,4})\b",
        q
    )

    if match:

        first = match.group(1)
        second = match.group(2)

        candidates = [
            f"{first}/{second}",
            f"{first}-{second}"
        ]

        if len(second) == 4:

            candidates += [
                f"{first}/{second[-2:]}",
                f"{first}-{second[-2:]}"
            ]

        for candidate in candidates:

            if candidate in ALL_SEASONS:
                return candidate

    # Match a standalone four-digit year
    match = re.search(
        r"\b(19\d{2}|20\d{2})\b",
        q
    )

    if match:

        year = int(
            match.group(1)
        )

        for season in ALL_SEASONS:

            if season_sort_key(
                season
            ) == year:
                return season

    return None

def detect_relative_season(
    question,
    context
):

    q = normalise_text(
        question
    )

    league = context.get(
        "league"
    )

    current_season = context.get(
        "season"
    )

    # --------------------------------------------------------
    # LAST / PREVIOUS SEASON
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "last season",
            "previous season",
            "season before",
            "year before"
        ]
    ):

        if league and current_season:

            return previous_season(
                league,
                current_season
            )

    # --------------------------------------------------------
    # THIS / CURRENT SEASON
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "this season",
            "current season"
        ]
    ):

        if league:

            return latest_season_for_league(
                league
            )

    return None


# ============================================================
# 11. INTENT DETECTION
# ============================================================

OUT_OF_SCOPE_PATTERN = re.compile(
    r"\b("
    r"players?|scorers?|top scorer|who scored|assists?|strikers?|"
    r"goalkeepers?|keepers?|managers?|coach(es)?|injur\w*|transfers?|"
    r"line-?ups?|xg|possession|pass(es)?|tackles?|"
    r"yellow cards?|red cards?|bookings?|attendance|referees?"
    r")\b"
)

LATEST_MATCH_PATTERN = re.compile(
    r"\b(last|latest|final|most recent)\b"
    r"(\W+\w+){0,3}?\W+"
    r"(match|matches|game|games|fixture|fixtures)\b"
)

POSITION_PATTERN = re.compile(
    r"\b(position|positions|finish|finished|finishing|place|placed|"
    r"standing|standings|rank|ranked|ranking|league table|table)\b"
)

DOMINANCE_PATTERN = re.compile(
    r"\b(dominan\w*|top two|top 2|best team|strongest team|"
    r"most successful team|who won the league|champions?)\b"
)

GOAL_COUNT_PATTERN = re.compile(
    r"\b(how many|total|tally|number of|scored|score)\b"
)


def detect_intent(question, has_team=False):
    """Classify a question into one of the supported intents.

    Rules are checked in a fixed order. More specific intents
    (dominance, home vs away) come before general ones (goals),
    so a question such as "most dominant ... by points, goal
    difference or goals scored" is not mistaken for a goals question.
    """

    q = normalise_text(question)

    # Questions the match-level data cannot answer
    if OUT_OF_SCOPE_PATTERN.search(q):
        return "out_of_scope"

    # "last Bundesliga match", "final match of the season", "latest game"
    if LATEST_MATCH_PATTERN.search(q):
        return "latest_match"

    # League-level comparison across measures
    if DOMINANCE_PATTERN.search(q):
        return "dominance"

    # Home vs away comparison
    if "home" in q and "away" in q:
        return "home_away"

    # League position / standings
    if POSITION_PATTERN.search(q):
        return "league_position"

    # Goals scored (conceded is handled as a follow-up)
    if (
        re.search(r"\bgoals?\b", q)
        and "conced" not in q
        and (has_team or GOAL_COUNT_PATTERN.search(q))
    ):
        return "goals"

    # General team performance
    if any(
        phrase in q
        for phrase in [
            "how did", "how has", "how have", "how is", "how are",
            "perform", "performance", "season summary",
            "how are they doing", "how did they do"
        ]
    ):
        return "team_performance"

    # Explicit follow-up
    if any(
        phrase in q
        for phrase in [
            "what about", "how about", "and their",
            "compared with", "compared to"
        ]
    ):
        return "follow_up"

    # Short contextual follow-up ("goals conceded?", "and points?")
    if (
        len(q.split()) <= 5
        and any(
            word in q
            for word in ["goals", "conceded", "points", "wins", "losses", "shots"]
        )
    ):
        return "follow_up"

    return "unknown"


# ============================================================
# 12. RESOLVE CONTEXT
# ============================================================

def resolve_context(
    question,
    conversation_context
):

    # ========================================================
    # Detect entities explicitly mentioned in THIS question
    # ========================================================

    detected_team = detect_team(
        question
    )

    detected_league = detect_league(
        question
    )

    detected_season = detect_season(
        question
    )

    # ========================================================
    # CASE 1:
    # A NEW TEAM IS EXPLICITLY MENTIONED
    #
    # Do NOT inherit league/season from previous conversation.
    # Work them out again for this team.
    # ========================================================

    if detected_team:

        team = detected_team

        # Use league from question if supplied
        league = detected_league

        # Use season from question if supplied
        season = detected_season

        # Otherwise keep the season from the conversation,
        # if this team played in it ("What about Barcelona?")
        season_from_context = False

        if not season and conversation_context.get("season"):

            previous = conversation_context["season"]

            played = df[
                (
                    (df["HomeTeam"] == team)
                    |
                    (df["AwayTeam"] == team)
                )
                &
                (df["Season"] == previous)
            ]

            if not played.empty:
                season = previous
                season_from_context = True

        # ----------------------------------------------------
        # Infer league from the newly named team
        # ----------------------------------------------------

        if not league:

            team_rows = df[
                (df["HomeTeam"] == team)
                |
                (df["AwayTeam"] == team)
            ].copy()

            # If a season was explicitly supplied,
            # use it to help identify the league
            if season:

                season_rows = team_rows[
                    team_rows["Season"] == season
                ]

                if not season_rows.empty:
                    team_rows = season_rows

            if not team_rows.empty:

                # Use most recent occurrence
                latest_row = (
                    team_rows
                    .sort_values(
                        "Date",
                        ascending=False
                    )
                    .iloc[0]
                )

                league = latest_row[
                    "League"
                ]

        # ----------------------------------------------------
        # Infer latest season for this team + league
        # ----------------------------------------------------

        if not season:

            team_rows = df[
                (df["HomeTeam"] == team)
                |
                (df["AwayTeam"] == team)
            ].copy()

            if league:

                team_rows = team_rows[
                    team_rows["League"] == league
                ]

            if not team_rows.empty:

                seasons = (
                    team_rows["Season"]
                    .dropna()
                    .unique()
                )

                if len(seasons) > 0:

                    season = sorted(
                        seasons,
                        key=season_sort_key,
                        reverse=True
                    )[0]

        return {
            "team": team,
            "league": league,
            "season": season,
            "season_source": (
                "question" if detected_season
                else "context" if season_from_context
                else "default"
            )
        }

    # ========================================================
    # CASE 2:
    # A NEW LEAGUE IS EXPLICITLY MENTIONED
    #
    # Example:
    # "Which teams dominate the Bundesliga?"
    #
    # Don't inherit Serie A from a previous question.
    # ========================================================

    if detected_league:

        league = detected_league
        season = detected_season

        # Team can be inherited only where useful,
        # but generally a league-level question doesn't need it
        team = None

        if not season:

            season = latest_season_for_league(
                league
            )

        return {
            "team": team,
            "league": league,
            "season": season,
            "season_source": (
                "question" if detected_season else "default"
            )
        }

    # ========================================================
    # CASE 3:
    # EXPLICIT SEASON BUT NO NEW TEAM/LEAGUE
    #
    # This can legitimately modify the current context.
    # ========================================================

    if detected_season:

        return {
            "team": conversation_context.get(
                "team"
            ),

            "league": conversation_context.get(
                "league"
            ),

            "season": detected_season,
            "season_source": "question"
        }

    # ========================================================
    # CASE 4:
    # NO NEW ENTITY
    #
    # This is a genuine conversational follow-up.
    #
    # Example:
    # "What about goals conceded?"
    # ========================================================

    return {
        "team": conversation_context.get(
            "team"
        ),

        "league": conversation_context.get(
            "league"
        ),

        "season": conversation_context.get(
            "season"
        ),

        "season_source": "context"
    }

    # ---------------------------------------------
    # Reuse previous context if omitted
    # ---------------------------------------------

    if not team:

        team = conversation_context.get(
            "team"
        )

    if not league:

        league = conversation_context.get(
            "league"
        )

    if not season:

        season = conversation_context.get(
            "season"
        )

    # ---------------------------------------------
    # Infer league from team
    # ---------------------------------------------

    if team and not league:

        team_rows = df[
            (df["HomeTeam"] == team)
            |
            (df["AwayTeam"] == team)
        ]

        if season:

            team_rows = team_rows[
                team_rows["Season"]
                ==
                season
            ]

        leagues = (
            team_rows["League"]
            .dropna()
            .unique()
        )

        if len(leagues) == 1:

            league = leagues[0]

        elif len(leagues) > 0:

            # Prefer latest/current dataset league
            latest_rows = (
                team_rows
                .sort_values(
                    "Date",
                    ascending=False
                )
            )

            league = (
                latest_rows.iloc[0][
                    "League"
                ]
            )

    # ---------------------------------------------
    # Infer latest season
    # ---------------------------------------------

    if not season:

        if team:

            team_rows = df[
                (df["HomeTeam"] == team)
                |
                (df["AwayTeam"] == team)
            ]

            if league:

                team_rows = team_rows[
                    team_rows["League"]
                    ==
                    league
                ]

            if not team_rows.empty:

                seasons = (
                    team_rows["Season"]
                    .dropna()
                    .unique()
                )

                season = sorted(
                    seasons,
                    key=season_sort_key,
                    reverse=True
                )[0]

        elif league:

            season = latest_season_for_league(
                league
            )

    return {
        "team": team,
        "league": league,
        "season": season
    }


# ============================================================
# 13. FILTER DATA
# ============================================================

def get_context_data(
    league=None,
    season=None
):

    data = df.copy()

    if league:

        data = data[
            data["League"]
            ==
            league
        ]

    if season:

        data = data[
            data["Season"]
            ==
            season
        ]

    return data


# ============================================================
# 14. RESPONSE HELPERS
# ============================================================

def ordinal(number):

    number = int(number)

    if 10 <= number % 100 <= 20:
        suffix = "th"

    else:

        suffix = {
            1: "st",
            2: "nd",
            3: "rd"
        }.get(
            number % 10,
            "th"
        )

    return f"{number}{suffix}"


def source_text(
    league,
    season,
    matches=None
):

    text = (
        f"{league} · {season}"
    )

    if matches is not None:

        text += (
            f" · {matches} match{'es' if matches != 1 else ''} analysed"
        )

    return text


# ============================================================
# 15. ANSWER GENERATION
# ============================================================

def answer_latest_match(
    context
):

    team = context["team"]
    league = context["league"]
    season = context["season"]

    if not team:

        return {
            "text": (
                "Which team would you like me to check?"
            ),
            "table": None,
            "source": None
        }

    data = get_context_data(
        league,
        season
    )

    matches = data[
        (data["HomeTeam"] == team)
        |
        (data["AwayTeam"] == team)
    ].sort_values(
        "Date",
        ascending=False
    )

    if matches.empty:

        return {
            "text": (
                f"I couldn't find a match for {team} "
                "with the current league and season."
            ),
            "table": None,
            "source": None
        }

    row = matches.iloc[0]

    home = row["HomeTeam"]
    away = row["AwayTeam"]

    hg = int(
        row["FTHG"]
    )

    ag = int(
        row["FTAG"]
    )

    date_text = (
        row["Date"]
        .strftime(
            "%d %B %Y"
        )
    )

    text = (
        f"{team}'s last match was "
        f"{home} {hg}-{ag} {away} "
        f"on {date_text}."
    )

    result_table = pd.DataFrame(
        {
            "Home": [home],
            "Score": [
                f"{hg}-{ag}"
            ],
            "Away": [away],
            "Date": [date_text]
        }
    )

    return {
        "text": text,
        "table": result_table,
        "source": source_text(
            row["League"],
            row["Season"],
            1
        )
    }


def answer_league_position(
    context
):

    team = context["team"]
    league = context["league"]
    season = context["season"]

    if not team and not league:

        return {
            "text": (
                "Which team or league would you like the standings for?"
            ),
            "table": None,
            "source": None
        }

    data = get_context_data(
        league,
        season
    )

    table = calculate_table(
        data
    )

    columns = ["Pos", "Team", "P", "W", "D", "L", "GF", "GA", "GD", "Pts"]

    # League-level question: show the top of the table
    if not team:

        leader = table.iloc[0]

        return {
            "text": (
                f"{leader['Team']} top the {season} {league} table "
                f"with {int(leader['Pts'])} points."
            ),
            "table": table[columns].head(10),
            "source": source_text(
                league,
                season,
                len(data)
            )
        }

    row = table[
        table["Team"] == team
    ]

    if row.empty:

        return {
            "text": (
                f"I couldn't find {team} in the {season} {league} table."
            ),
            "table": None,
            "source": None
        }

    position = int(
        row.iloc[0]["Pos"]
    )

    points = int(
        row.iloc[0]["Pts"]
    )

    text = (
        f"{team} finished {ordinal(position)} "
        f"in the {season} {league} table with {points} points."
    )

    return {
        "text": text,
        "table": row[columns],
        "source": source_text(
            league,
            season,
            len(data)
        )
    }


def answer_goals(context):

    team = context["team"]
    league = context["league"]
    season = context["season"]

    if not team:
        return {
            "text": "Which team's goals would you like me to check?",
            "table": None,
            "source": None
        }

    data = get_context_data(
        league,
        season
    )

    stats = get_team_stats(
        data,
        team
    )

    # No matches found
    if stats["Matches"] == 0:
        return {
            "text": (
                f"I couldn't find any {team} matches "
                f"in {league} for the {season} season."
            ),
            "table": None,
            "source": None
        }

    text = (
        f"{team} scored "
        f"{stats['Goals For']} goals "
        f"in the {season} {league} season."
    )

    result_table = pd.DataFrame(
        {
            "Team": [team],
            "Goals": [
                stats["Goals For"]
            ],
            "Matches": [
                stats["Matches"]
            ],
            "Goals / Match": [
                stats["Goals / Match"]
            ]
        }
    )

    return {
        "text": text,
        "table": result_table,
        "source": source_text(
            league,
            season,
            stats["Matches"]
        )
    }


def answer_team_performance(context):

    team = context["team"]
    league = context["league"]
    season = context["season"]

    # ========================================================
    # CHECK TEAM
    # ========================================================

    if not team:

        return {
            "text": (
                "Which team would you like me to analyse?"
            ),
            "table": None,
            "source": None
        }

    # ========================================================
    # GET SEASON DATA
    # ========================================================

    data = get_context_data(
        league,
        season
    )

    # ========================================================
    # GET TEAM STATISTICS
    # ========================================================

    stats = get_team_stats(
        data,
        team
    )

    if stats["Matches"] == 0:

        return {
            "text": (
                f"I couldn't find any {team} matches "
                f"in {league} for the {season} season."
            ),
            "table": None,
            "source": None
        }

    # ========================================================
    # CALCULATE LEAGUE TABLE
    # ========================================================

    league_table = calculate_table(
        data
    )

    team_row = league_table[
        league_table["Team"] == team
    ]

    # ========================================================
    # POSITION / GOAL DIFFERENCE
    # ========================================================

    if not team_row.empty:

        position = int(
            team_row.iloc[0]["Pos"]
        )

        goal_difference = int(
            team_row.iloc[0]["GD"]
        )

        position_text = (
            f"They finished {ordinal(position)} "
            f"in the {league} table"
        )

    else:

        position = None

        goal_difference = (
            stats["Goals For"]
            -
            stats["Goals Against"]
        )

        position_text = (
            "Their league position could not be calculated"
        )

    # ========================================================
    # CREATE SUMMARY
    # ========================================================

    text = (
        f"{team} played {stats['Matches']} matches "
        f"in the {season} {league} season. "
        f"{position_text} with {stats['Points']} points. "
        f"They won {stats['Wins']}, "
        f"drew {stats['Draws']} and lost {stats['Losses']} matches. "
        f"They scored {stats['Goals For']} goals "
        f"and conceded {stats['Goals Against']}, "
        f"giving them a goal difference of {goal_difference:+d}. "
        f"Their win rate was {stats['Win Rate']:.1f}% "
        f"and they averaged {stats['Points / Match']:.2f} "
        f"points per match."
    )

    # ========================================================
    # RESULT TABLE
    # ========================================================

    result_table = pd.DataFrame(
        {
            "Metric": [
                "League Position",
                "Matches",
                "Wins",
                "Draws",
                "Losses",
                "Points",
                "Goals For",
                "Goals Against",
                "Goal Difference",
                "Win Rate",
                "Goals / Match",
                "Points / Match"
            ],

            "Value": [
                (
                    ordinal(position)
                    if position is not None
                    else "N/A"
                ),
                stats["Matches"],
                stats["Wins"],
                stats["Draws"],
                stats["Losses"],
                stats["Points"],
                stats["Goals For"],
                stats["Goals Against"],
                f"{goal_difference:+d}",
                f"{stats['Win Rate']:.1f}%",
                stats["Goals / Match"],
                stats["Points / Match"]
            ]
        }
    )

    # ========================================================
    # RETURN
    # ========================================================

    return {
        "text": text,
        "table": result_table,
        "source": source_text(
            league,
            season,
            stats["Matches"]
        )
    }

def answer_home_away(context):

    team = context["team"]
    league = context["league"]
    season = context["season"]

    if not team:
        return {
            "text": (
                "Which team would you like me to compare "
                "at home and away?"
            ),
            "table": None,
            "source": None
        }

    data = get_context_data(
        league,
        season
    )

    stats = get_home_away_stats(
        data,
        team
    )

    total_matches = (
        stats["home_matches"]
        +
        stats["away_matches"]
    )

    if total_matches == 0:
        return {
            "text": (
                f"I couldn't find any {team} matches "
                f"in {league} for the {season} season."
            ),
            "table": None,
            "source": None
        }

    home_win = stats["home_win_rate"]
    away_win = stats["away_win_rate"]

    # Difference from unrounded rates, then rounded once
    raw_home = stats["home_wins"] / stats["home_matches"] * 100 if stats["home_matches"] else 0
    raw_away = stats["away_wins"] / stats["away_matches"] * 100 if stats["away_matches"] else 0
    difference = round(abs(raw_home - raw_away), 1)

    home_record = f"{stats['home_wins']}-{stats['home_draws']}-{stats['home_losses']}"
    away_record = f"{stats['away_wins']}-{stats['away_draws']}-{stats['away_losses']}"

    if home_win > away_win:

        text = (
            f"{team} won a higher share of their matches at home in "
            f"{season}: {home_win:.1f}% at home "
            f"({stats['home_wins']} of {stats['home_matches']}) compared with "
            f"{away_win:.1f}% away ({stats['away_wins']} of {stats['away_matches']}), "
            f"a difference of {difference:.1f} percentage points. "
            f"They earned {stats['home_points']} points at home and "
            f"{stats['away_points']} away."
        )

    elif away_win > home_win:

        text = (
            f"{team} won a higher share of their matches away from home in "
            f"{season}: {away_win:.1f}% away "
            f"({stats['away_wins']} of {stats['away_matches']}) compared with "
            f"{home_win:.1f}% at home ({stats['home_wins']} of {stats['home_matches']}), "
            f"a difference of {difference:.1f} percentage points. "
            f"They earned {stats['away_points']} points away and "
            f"{stats['home_points']} at home."
        )

    else:

        text = (
            f"{team} had the same win rate at home and away in {season}, "
            f"{home_win:.1f}%. They earned {stats['home_points']} points "
            f"at home and {stats['away_points']} away."
        )

    result_table = pd.DataFrame(
        {
            "Metric": [
                "Matches",
                "W-D-L",
                "Win Rate",
                "Points",
                "Points / Match",
                "Goals Scored",
                "Goals Conceded",
                "Goal Difference"
            ],

            "Home": [
                stats["home_matches"],
                home_record,
                f"{home_win:.1f}%",
                stats["home_points"],
                f"{stats['home_points_per_match']:.2f}",
                stats["home_goals"],
                stats["home_conceded"],
                f"{stats['home_goals'] - stats['home_conceded']:+d}"
            ],

            "Away": [
                stats["away_matches"],
                away_record,
                f"{away_win:.1f}%",
                stats["away_points"],
                f"{stats['away_points_per_match']:.2f}",
                stats["away_goals"],
                stats["away_conceded"],
                f"{stats['away_goals'] - stats['away_conceded']:+d}"
            ]
        }
    )

    return {
        "text": text,
        "table": result_table,
        "source": source_text(
            league,
            season,
            total_matches
        )
    }


def answer_dominance(
    context
):

    league = context["league"]
    season = context["season"]

    if not league:

        return {
            "text": (
                "Which league would you like me to compare?"
            ),
            "table": None,
            "source": None
        }

    data = get_context_data(
        league,
        season
    )

    table = calculate_table(
        data
    )

    if len(table) < 2:

        return {
            "text": (
                "I couldn't find enough teams to compare."
            ),
            "table": None,
            "source": None
        }

    measures = [
        ("points", "Pts", ""),
        ("goal difference", "GD", "+"),
        ("goals scored", "GF", "")
    ]

    leaders = {}

    for label, column, sign in measures:

        ranked = table.sort_values(
            [column, "Pts"],
            ascending=False
        )

        top = ranked.iloc[0]
        second = ranked.iloc[1]

        leaders[label] = {
            "team": top["Team"],
            "value": int(top[column]),
            "runner_up": second["Team"],
            "runner_up_value": int(second[column]),
            "sign": sign
        }

    def fmt(value, sign):
        return f"{value:+d}" if sign else f"{value}"

    parts = [
        f"on {label}, {info['team']} lead with "
        f"{fmt(info['value'], info['sign'])} "
        f"({info['runner_up']} {fmt(info['runner_up_value'], info['sign'])})"
        for label, info in leaders.items()
    ]

    leader_teams = {info["team"] for info in leaders.values()}

    if len(leader_teams) == 1:

        verdict = (
            f"{next(iter(leader_teams))} lead on all three measures, "
            "so the answer does not depend on how dominance is measured."
        )

    else:

        by_team = {}

        for label, info in leaders.items():
            by_team.setdefault(info["team"], []).append(label)

        described = [
            f"{team} on {' and '.join(labels)}"
            for team, labels in by_team.items()
        ]

        verdict = (
            "The answer depends on how dominance is measured: "
            + "; ".join(described)
            + "."
        )

    text = (
        f"In the {season} {league}, "
        + "; ".join(parts)
        + ". "
        + verdict
    )

    # Show the top three by points plus any measure leader outside them
    show_teams = list(table.head(3)["Team"])

    for team in leader_teams:
        if team not in show_teams:
            show_teams.append(team)

    result_table = (
        table[table["Team"].isin(show_teams)]
        [["Pos", "Team", "P", "Pts", "GD", "GF", "Goals/Game"]]
        .rename(
            columns={
                "Pts": "Points",
                "GD": "Goal Difference",
                "GF": "Goals Scored"
            }
        )
    )

    return {
        "text": text,
        "table": result_table,
        "source": source_text(
            league,
            season,
            len(data)
        )
    }


def answer_out_of_scope():

    return {
        "text": (
            "This assistant only has match-level data: results, scores, "
            "goals and shots for each match. It can't answer questions "
            "about individual players, managers, line-ups, cards or "
            "possession. Try asking about a team's results, goals, league "
            "position or home and away record."
        ),
        "table": None,
        "source": None
    }


# ============================================================
# 16. FOLLOW-UP ANSWERS
# ============================================================

def answer_follow_up(
    question,
    context
):

    q = normalise_text(
        question
    )

    team = context.get(
        "team"
    )

    league = context.get(
        "league"
    )

    season = context.get(
        "season"
    )

    if not team:

        return {
            "text": (
                "I need a team before I can answer that follow-up."
            ),
            "table": None,
            "source": None
        }

    data = get_context_data(
        league,
        season
    )

    stats = get_home_away_stats(
        data,
        team
    )

    if "conced" in q:

        text = (
            f"{team} conceded "
            f"{stats['home_conceded_per_match']:.2f} goals per match "
            f"at home and "
            f"{stats['away_conceded_per_match']:.2f} away."
        )

        result_table = pd.DataFrame(
            {
                "Metric": [
                    "Goals Conceded",
                    "Goals Conceded / Match"
                ],

                "Home": [
                    stats["home_conceded"],
                    stats[
                        "home_conceded_per_match"
                    ]
                ],

                "Away": [
                    stats["away_conceded"],
                    stats[
                        "away_conceded_per_match"
                    ]
                ]
            }
        )

    elif "goal" in q:

        text = (
            f"{team} scored "
            f"{stats['home_goals_per_match']:.2f} goals per match "
            f"at home and "
            f"{stats['away_goals_per_match']:.2f} away."
        )

        result_table = pd.DataFrame(
            {
                "Metric": [
                    "Goals Scored",
                    "Goals / Match"
                ],

                "Home": [
                    stats["home_goals"],
                    stats[
                        "home_goals_per_match"
                    ]
                ],

                "Away": [
                    stats["away_goals"],
                    stats[
                        "away_goals_per_match"
                    ]
                ]
            }
        )

    elif "point" in q:

        text = (
            f"{team} averaged "
            f"{stats['home_points_per_match']:.2f} points per home match "
            f"and {stats['away_points_per_match']:.2f} "
            f"points per away match."
        )

        result_table = pd.DataFrame(
            {
                "Metric": [
                    "Points",
                    "Points / Match"
                ],

                "Home": [
                    stats["home_points"],
                    stats[
                        "home_points_per_match"
                    ]
                ],

                "Away": [
                    stats["away_points"],
                    stats[
                        "away_points_per_match"
                    ]
                ]
            }
        )

    else:

        return answer_home_away(
            context
        )

    return {
        "text": text,
        "table": result_table,
        "source": source_text(
            league,
            season,
            (
                stats["home_matches"]
                +
                stats["away_matches"]
            )
        )
    }


# ============================================================
# 17. MAIN QUERY PROCESSOR
# ============================================================

def process_question(
    question,
    previous_context
):

    # ========================================================
    # RESOLVE TEAM / LEAGUE / SEASON
    # ========================================================

    context = resolve_context(
        question,
        previous_context
    )

    # ========================================================
    # CHECK FOR RELATIVE SEASON
    #
    # Examples:
    # "and last season"
    # "previous season"
    # "the season before"
    # "this season"
    # ========================================================

    relative_season = detect_relative_season(
        question,
        previous_context
    )

    if relative_season:
        context["season"] = relative_season

    # ========================================================
    # DETECT INTENT
    # ========================================================

    intent = detect_intent(
        question,
        has_team=detect_team(question) is not None
    )

    q = normalise_text(
        question
    )

    # ========================================================
    # RELATIVE-SEASON FOLLOW-UP
    #
    # Example:
    #
    # User: How did Liverpool perform this season?
    # User: And last season?
    #
    # Keep the previous intent: team_performance
    # ========================================================

    relative_season_question = any(
        phrase in q
        for phrase in [
            "last season",
            "previous season",
            "season before",
            "year before",
            "this season",
            "current season"
        ]
    )

    if (
        relative_season_question
        and
        intent == "unknown"
    ):

        previous_intent = previous_context.get(
            "intent"
        )

        if previous_intent:
            intent = previous_intent

    # ========================================================
    # BARE TEAM OR LEAGUE (no question words)
    # e.g. "Real Madrid 2021/22" or "Serie A 2022/23"
    # ========================================================

    if intent == "unknown":

        if detect_team(question):
            intent = "team_performance"

        elif detect_league(question):
            intent = "league_position"

    # ========================================================
    # GENERIC FOLLOW-UP
    # ========================================================

    if intent == "follow_up":

        previous_intent = previous_context.get(
            "intent"
        )

        # These are specific metric follow-ups and should
        # continue through answer_follow_up()
        metric_follow_up = any(
            word in q
            for word in [
                "conceded",
                "points",
                "goals",
                "wins",
                "losses"
            ]
        )

        # Otherwise retain the previous intent
        if (
            not metric_follow_up
            and
            previous_intent
        ):
            intent = previous_intent

    # ========================================================
    # GENERATE ANSWER
    # ========================================================

    if intent == "out_of_scope":

        result = answer_out_of_scope()

    elif intent == "latest_match":

        result = answer_latest_match(
            context
        )

    elif intent == "league_position":

        result = answer_league_position(
            context
        )

    elif intent == "goals":

        result = answer_goals(
            context
        )

    elif intent == "team_performance":

        result = answer_team_performance(
            context
        )

    elif intent == "home_away":

        result = answer_home_away(
            context
        )

    elif intent == "dominance":

        result = answer_dominance(
            context
        )

    elif intent == "follow_up":

        result = answer_follow_up(
            question,
            context
        )

    else:

        result = {
            "text": (
                "I can help with match results, league position, "
                "goals scored, team performance, home-versus-away "
                "performance, and league comparisons. "
                "Try asking a football question in natural language."
            ),
            "table": None,
            "source": None
        }

    # ========================================================
    # SAY WHEN A SEASON WAS ASSUMED
    # ========================================================

    if (
        ANNOUNCE_DEFAULT_SEASON
        and context.get("season_source") == "default"
        and not relative_season
        and result.get("source")
        and context.get("season")
    ):

        result["text"] = (
            result["text"]
            + f" (No season was given, so this uses {context['season']}, "
            "the latest season in the data. Name a season, e.g. 2023/24, "
            "to check another.)"
        )

    # ========================================================
    # STORE CONTEXT FOR NEXT QUESTION
    # ========================================================

    if intent == "follow_up" and previous_context.get("intent"):
        context["intent"] = previous_context["intent"]
    else:
        context["intent"] = intent

    result["intent"] = intent
    result["context"] = context

    return result


# ============================================================
# 18. CSS
# ============================================================

CSS = """

body {
    background: #f4f6f8;
    font-family: Arial, Helvetica, sans-serif;
    color: #1f2937;
}

.app-header {
    background: #111a2f;
    color: white;
    padding: 17px 26px;
    font-size: 21px;
    font-weight: 700;
}

.app-header span {
    font-weight: 400;
    color: #b9c0cc;
}

.chat-shell {
    max-width: 950px;
    margin: 0 auto;
    min-height: calc(100vh - 60px);
    padding: 30px 25px 120px 25px;
}

.intro-card {
    background: white;
    border: 1px solid #e1e5ea;
    border-radius: 12px;
    padding: 30px;
    margin-top: 35px;
}

.intro-title {
    font-size: 28px;
    font-weight: 700;
    margin-bottom: 8px;
}

.intro-text {
    color: #6b7280;
    font-size: 15px;
    line-height: 1.6;
}

.chat-message {
    margin-bottom: 22px;
}

.message-label {
    font-size: 12px;
    font-weight: 700;
    color: #6b7280;
    margin-bottom: 6px;
    text-transform: uppercase;
    letter-spacing: .4px;
}

.user-bubble {
    background: #e9eef8;
    border-radius: 14px;
    padding: 14px 17px;
    max-width: 720px;
    margin-left: auto;
    line-height: 1.5;
}

.assistant-bubble {
    background: white;
    border: 1px solid #e0e5eb;
    border-radius: 14px;
    padding: 18px;
    max-width: 820px;
    line-height: 1.6;
}

.answer-text {
    font-size: 16px;
    margin-bottom: 15px;
}

.source-box {
    margin-top: 15px;
    padding-top: 12px;
    border-top: 1px solid #e7e9ed;
    color: #758091;
    font-size: 12px;
}

.context-box {
    margin-top: 10px;
    font-size: 11px;
    color: #9aa2ae;
}

.input-dock {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(255,255,255,.96);
    border-top: 1px solid #e1e5ea;
    padding: 16px;
    z-index: 50;
}

.input-inner {
    max-width: 900px;
    margin: auto;
}

.input-row {
    display: flex;
    gap: 10px;
    align-items: center;
}

.input-row .form-group {
    flex-grow: 1;
    margin-bottom: 0;
}

.input-row input {
    height: 50px;
    border-radius: 25px !important;
    padding-left: 20px;
    font-size: 15px;
}

.send-button {
    border-radius: 24px !important;
    min-width: 95px;
    height: 47px;
}

table {
    font-size: 14px;
}

.table > thead {
    background: #f6f8fa;
}

.clear-row {
    margin-top: 12px;
    text-align: right;
}
"""


# ============================================================
# 19. JAVASCRIPT
# ============================================================

JS = """

document.addEventListener("DOMContentLoaded", function() {

    document.addEventListener(
        "keydown",
        function(event) {

            if (
                event.key === "Enter" &&
                event.target.id === "question"
            ) {

                event.preventDefault();

                const button =
                    document.getElementById(
                        "send_button"
                    );

                if (button) {
                    button.click();
                }
            }
        }
    );

});


// Scroll to the newest answer whenever the conversation re-renders.
// The answer's first line is placed near the top of the window, so a
// long answer with a table can be read from the start.
$(document).on("shiny:value", function(event) {

    if (event.name !== "conversation_ui") {
        return;
    }

    // Wait until Shiny has inserted the new HTML
    setTimeout(function() {

        const answers = document.querySelectorAll(".assistant-bubble");

        if (answers.length === 0) {
            return;
        }

        const latest = answers[answers.length - 1];

        const top = latest.getBoundingClientRect().top
            + window.pageYOffset
            - 90;

        window.scrollTo({
            top: top,
            behavior: "smooth"
        });

    }, 100);
});

"""


# ============================================================
# 20. USER INTERFACE
# ============================================================

app_ui = ui.page_fluid(

    ui.tags.style(
        CSS
    ),

    ui.tags.script(
        JS
    ),

    ui.div(

        "EURO ",
        ui.tags.span(
            "FOOTBALL ASSISTANT"
        ),

        class_="app-header"
    ),

    ui.div(

        ui.output_ui(
            "conversation_ui"
        ),

        class_="chat-shell"
    ),

    ui.div(

        ui.div(

            ui.div(

                ui.input_text(
                    "question",
                    None,
                    placeholder=(
                        "Ask about teams, matches, "
                        "standings or performance..."
                    )
                ),

                ui.input_action_button(
                    "send_button",
                    "Send",
                    class_="btn-primary send-button"
                ),

                class_="input-row"
            ),

            ui.div(

                ui.input_action_button(
                    "clear_chat",
                    "Clear conversation",
                    class_="btn btn-light btn-sm"
                ),

                class_="clear-row"
            ),

            class_="input-inner"
        ),

        class_="input-dock"
    )
)


# ============================================================
# 21. SERVER
# ============================================================

def server(
    input,
    output,
    session
):

    messages = reactive.value(
        []
    )

    context = reactive.value(
    {
        "team": None,
        "league": None,
        "season": None,
        "intent": None
    }
)


    # ========================================================
    # SEND QUESTION
    # ========================================================

    @reactive.effect
    @reactive.event(
        input.send_button
    )
    def send_question():

        question = input.question()

        if not question:
            return

        question = question.strip()

        if not question:
            return

        previous_context = (
            context()
        )

        result = process_question(
            question,
            previous_context
        )

        new_messages = list(
            messages()
        )

        new_messages.append(
            {
                "role": "user",
                "text": question
            }
        )

        new_messages.append(
            {
                "role": "assistant",
                "text": result["text"],
                "table": result["table"],
                "source": result["source"],
                "intent": result["intent"],
                "context": result["context"]
            }
        )

        messages.set(
            new_messages
        )

        # Store conversation context
        new_context = (
            previous_context.copy()
        )

        resolved = result[
            "context"
        ]

        for key in [
        "team",
        "league",
        "season",
        "intent"
        ]:

            if resolved.get(key):

                new_context[key] = (
                    resolved[key]
                )

        context.set(
            new_context
        )

        # Clear input
        ui.update_text(
            "question",
            value="",
            session=session
        )


    # ========================================================
    # CLEAR CONVERSATION
    # ========================================================

    @reactive.effect
    @reactive.event(
        input.clear_chat
    )
    def clear_conversation():

        messages.set(
            []
        )

        context.set(
    {
        "team": None,
        "league": None,
        "season": None,
        "intent": None
    }
)

        ui.update_text(
            "question",
            value="",
            session=session
        )


    # ========================================================
    # RENDER TABLE
    # ========================================================

    def table_html(table):

        if table is None:
            return None

        if table.empty:
            return None

        return ui.HTML(
            table.to_html(
                index=False,
                classes=[
                    "table",
                    "table-hover"
                ],
                border=0
            )
        )


    # ========================================================
    # CONVERSATION UI
    # ========================================================

    @render.ui
    def conversation_ui():

        current_messages = (
            messages()
        )

        if not current_messages:

            return ui.div(

                ui.div(
                    "Ask about European football",
                    class_="intro-title"
                ),

                ui.div(
                    (
                        "Ask questions about match results, "
                        "league standings, goals, home and away "
                        "performance, or comparisons between teams. "
                        "The data covers match results only, not players."
                    ),
                    class_="intro-text"
                ),

                class_="intro-card"
            )

        rendered_messages = []

        for message in current_messages:

            if message[
                "role"
            ] == "user":

                rendered_messages.append(

                    ui.div(

                        ui.div(
                            "You",
                            class_="message-label"
                        ),

                        ui.div(
                            message["text"],
                            class_="user-bubble"
                        ),

                        class_="chat-message"
                    )
                )

            else:

                elements = [

                    ui.div(
                        "Assistant",
                        class_="message-label"
                    ),

                    ui.div(

                        ui.div(
                            message["text"],
                            class_="answer-text"
                        )
                    )
                ]

                table = message.get(
                    "table"
                )

                if table is not None:

                    rendered_table = (
                        table_html(
                            table
                        )
                    )

                    if rendered_table:

                        elements[-1].children.append(
                            rendered_table
                        )

                source = message.get(
                    "source"
                )

                if source:

                    elements[-1].children.append(

                        ui.div(

                            ui.tags.strong(
                                "Source: "
                            ),

                            source,

                            class_="source-box"
                        )
                    )

                rendered_messages.append(

                    ui.div(
                        *elements,
                        class_="chat-message assistant-bubble"
                    )
                )

        return ui.div(
            *rendered_messages
        )


# ============================================================
# 22. APP
# ============================================================

app = App(
    app_ui,
    server
)