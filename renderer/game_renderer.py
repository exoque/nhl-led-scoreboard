import logging
from calendar import month_abbr
from datetime import date

from renderer.renderer import Renderer
from renderer.scrolling_text_renderer import ScrollingTextRenderer
from renderer.team_logos import TeamLogos
from utils import convert_time


class GameRenderer(Renderer):
    KEY_GAME_RENDERER = 'game_renderer'

    def __init__(self, teams, config):
        super().__init__(config)
        self.scrolling_renderer = ScrollingTextRenderer(self.data, self.config, scroll_speed=10, text_y_pos_init=26)
        self.current_item = -1
        self.teams = teams
        self.logos = TeamLogos()

    def content_key(self, frame_time):
        game = self.__get_game()
        if game is None:
            return 'off_day'
        # Today's date is part of the key because pregame screens say "TODAY".
        return (game.key, game.game_status, game.game_date, game.game_time,
                game.period, game.time, game.home_score, game.away_score, date.today())

    def _do_render(self, image, draw, frame_time):
        self._render_graphical_version(self.__get_game(), image, draw)

    def __get_game(self):
        return None if not self.data else self.data.game

    def is_finished(self):
        return self.current_item >= -1 #len(self.data[DataSource.KEY_GAME_STATS_UPDATE][1])

    def __draw_team_logo(self, image, team_type, team_id, custom_logo_pos=None):
        if not str(team_id) in self.config.screen_config.team_logos_pos:
            logging.warning("No logo configuration for team id %d found.", team_id)
            return

        team_logo_pos = custom_logo_pos if custom_logo_pos is not None else self.config.screen_config.team_logos_pos[str(team_id)][team_type]
        team_logo = self.logos.get(self.teams[team_id].abbreviation)
        y_pos = team_logo_pos["y"] if self.is_finished() else team_logo_pos["y"] - 6
        image.paste(team_logo, (team_logo_pos["x"], y_pos))

    def __draw_team_logos(self, image, home_team_id, away_team_id):
        self.__draw_team_logo(image, 'home', home_team_id)
        self.__draw_team_logo(image, 'away', away_team_id)

    def __draw_status_text(self, draw, first_line, second_line, third_line):
        self._render_center_text(draw, first_line, 0)
        self._render_center_text(draw, second_line, self._move_to_next_line())
        self._render_center_text(draw, third_line, self._move_to_next_line()-1, self.font)

    # FIXME copied from GameDayRenderer
    @staticmethod
    def format_score(data):
        return '{}-{}'.format(data.away_score, data.home_score)

    def _render_graphical_version(self, data, image, draw):

        if self.__is_off_day(data):
            team_logo_home_pos = self.config.screen_config.team_logos_pos[str(self.config.app_config.fav_team_ids[0])]['home']
            team_logo_pos = {'y': team_logo_home_pos['y'], 'x': team_logo_home_pos['x'] - 12}

            self.__draw_team_logo(image, 'away', self.config.app_config.fav_team_ids[0], team_logo_pos)
            self._render_left_text(draw, 'NO GAME\nTODAY', 8, 2)
            return

        game_date = convert_time(data.game_date)
        logging.debug(game_date)
        logging.debug(data.game_status)

        if self.__is_pregame(data):
            self.__draw_status_text(draw, self.__get_date_string(game_date), self.__get_pregame_time_or_status(data.game_status, data.game_time), 'VS')
        elif self.__is_live_game(data):
            score = self.format_score(data)
            period = data.period
            time_period = data.time

            self.__draw_status_text(draw, period, time_period, score)
        else:
            game_date = self.__format_game_date(game_date)
            score = self.format_score(data)
            period = data.period

            # Only show the period if the game ended in Overtime "OT" or Shootouts "SO"
            if self.__is_final_game(data):
                time_period = "FINAL"
            elif period == "OT" or period == "SO":
                time_period = period
            else:
                time_period = data.time

            self.__draw_status_text(draw, game_date, time_period, score)

        self.__draw_team_logos(image, data.home_team_id, data.away_team_id)

    @staticmethod
    def __format_game_date(game_date):
        return '{} {}'.format(month_abbr[game_date.month], game_date.day)

    def __get_date_string(self, game_date):
        # game_date is a local datetime; compare its calendar day with today's.
        return "TODAY" if game_date.date() == date.today() else self.__format_game_date(game_date)

    @staticmethod
    def __is_pregame(data):
        return data.game_status in {1, 2, 8, 9}

    @staticmethod
    def __is_live_game(data):
        return data.game_status in {3, 4}

    @staticmethod
    def __is_final_game(data):
        return data.game_status in {5, 6, 7}

    @staticmethod
    def __is_off_day(data):
        return data is None

    @staticmethod
    def __get_pregame_time_or_status(status, game_time):
        if status == 8:
            return 'TBD'
        elif status == 9 or game_time is None:
            return 'PPD'
        else:
            return game_time
