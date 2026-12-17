from enum import IntFlag, unique


@unique
class GameStateChange(IntFlag):
    NONE = 1,
    GAME_START = 2,
    GAME_END = 4,
    PERIOD_START = 8,
    PERIOD_END = 16,
    HOME_TEAM_SCORED = 32,
    AWAY_TEAM_SCORED = 64,
    SCORE_CHANGED = 96


# Status codes (old statsapi numbering, see DataSourceNhl.__convert_game_state).
LIVE_GAME_STATES = {3, 4}
FINAL_GAME_STATES = {5, 6, 7}


class Game:

    def __init__(self, key, period, time, home_team_id, home_score, away_team_id, away_score, game_status, game_date, game_time, home_team, away_team, goals, period_number=None):
        self.key = key
        # period is the text shown on screen ('2nd', 'OT'); period_number is
        # the current period as a number, used to find the goals of a period.
        self.period = period
        self.period_number = period_number
        self.time = time
        self.home_team_id = home_team_id
        self.home_score = home_score
        self.away_team_id = away_team_id
        self.away_score = away_score
        self.game_status = game_status
        self.game_date = game_date
        self.game_time = game_time

        self.home_team = home_team
        self.away_team = away_team

        self.goals = goals

        self.game_state = GameStateChange.NONE

    def update(self, game):
        """Take over the values of a newer copy of this game.

        Returns the GameStateChange flags for what happened in between.
        """
        game_state = GameStateChange.NONE
        was_live = self.game_status in LIVE_GAME_STATES
        is_live = game.game_status in LIVE_GAME_STATES

        if game.game_status != self.game_status:
            if game.game_status == 1:
                game_state |= GameStateChange.GAME_START
            elif is_live and not was_live:
                game_state |= GameStateChange.PERIOD_START
            elif was_live and game.game_status in FINAL_GAME_STATES:
                game_state |= GameStateChange.GAME_END

        # The clock reads 'END' during intermissions.
        if is_live and self.time != 'END' and game.time == 'END':
            game_state |= GameStateChange.PERIOD_END

        if self.home_score < game.home_score:
            game_state |= GameStateChange.HOME_TEAM_SCORED

        if self.away_score < game.away_score:
            game_state |= GameStateChange.AWAY_TEAM_SCORED

        self.game_state = game_state

        self.period = game.period
        self.period_number = game.period_number
        self.time = game.time
        self.home_score = game.home_score
        self.away_score = game.away_score
        self.game_status = game.game_status
        self.game_time = game.game_time
        self.goals = game.goals

        return game_state

    def __repr__(self):
        return "Game[{}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}]".format(self.key, self.period, self.time, self.home_team_id, self.home_score, self.away_team_id, self.away_score, self.game_status, self.game_date, self.game_time, self.home_team, self.away_team)


class GameTeam:
    def __init__(self, key, name, stats, league_record, shootout_info):
        self.key = key
        self.name = name
        self.stats = stats
        self.league_record = league_record
        self.shootout_info = shootout_info

    def __repr__(self):
        return "{}, {}, {}, {}, {}".format(self.key, self.name, self.stats, self.league_record, self.shootout_info)


class GameTeamStats:
    def __init__(self, goals, shots_on_goal, goalie_pulled, num_skaters, power_play):
        self.goals = goals
        self.shots_on_goal = shots_on_goal
        self.goalie_pulled = goalie_pulled
        self.num_skaters = num_skaters
        self.power_play = power_play

    def __repr__(self):
        return "{}, {}, {}, {}, {}".format(self.goals, self.shots_on_goal, self.goalie_pulled, self.num_skaters, self.power_play)


class GameTeamLeagueRecord:
    def __init__(self, wins, losses, ot):
        self.wins = wins
        self.losses = losses
        self.ot = ot

    def __repr__(self):
        return "{}, {}, {}".format(self.wins, self.losses, self.ot)


class GameTeamShootoutInfo:
    def __init__(self, scores, attempts):
        self.scores = scores
        self.attempts = attempts

    def __repr__(self):
        return "{}, {}".format(self.scores, self.attempts)
