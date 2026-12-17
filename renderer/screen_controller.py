import time

from queue import Queue

from PIL import Image

from data.data_source import DataSource
from data.game import GameStateChange
from renderer.animation_renderer import AnimationRenderer
from renderer.boxscore_renderer import BoxscoreRenderer
from renderer.game_renderer import GameRenderer
from renderer.screen_config import ScreenConfig
from utils import parse_today

import logging

from enum import unique, Enum


@unique
class RenderState(Enum):
    Reset = 0,
    Game = 1,
    Goal_Light = 2,
    Goal_Scorer = 3,
    Goal_Result = 4,
    Goal_Reset = 5,
    Period_End_Start = 6,
    Period_End = 7,
    Game_End_Start = 8,
    Game_End = 9,


class ScreenController:
    # Seconds each step of the goal sequence stays on screen.
    STATE_DISPLAY_TIME = 5
    # Seconds between loop passes while nothing on screen animates. Animated
    # screens use config.sleep_time instead.
    IDLE_FRAME_INTERVAL = 0.25

    def __init__(self, config, render_surface, data_source, data, renderers):
        self.config = config
        self.render_surface = render_surface
        self.data_source = data_source
        self.data = data
        self.renderers = renderers
        self.frame_time = time.time()
        self.screen_config = ScreenConfig("64x32_config", self.frame_time)
        self.width = self.screen_config.width
        self.height = self.screen_config.height
        # What the display shows right now: (renderer, its content key), or
        # None if the last frame must be redrawn regardless.
        self.screen_key = None
        self.screen_renderer = None
        self.config.data_needed = {}
        self.display_time = 5
        self.start_time = None
        self.current_game = None
        self.priority_game = None
        self.render_state = RenderState.Game
        self.state_start_time = time.time()
        self.event_queue = Queue()

    def run(self):
        self.config.data_needed = {DataSource.KEY_GAMES: {}, DataSource.KEY_GAME_STATS_UPDATE: {}, DataSource.KEY_GAME_INFO: {},
                       DataSource.KEY_GAME_STATS: {}}

        while True:
            self.frame_time = time.time()

            if self.data_source.must_update(self.frame_time):
                self.update_data()

            self.render()
            time.sleep(self.__frame_interval())

    def update_data(self):
        logging.debug("Entered update_data, time: %d", self.frame_time)
        today = parse_today(self.config)
        current_date = self.config.data_needed[DataSource.KEY_GAMES]['date'] if DataSource.KEY_GAMES in self.config.data_needed and 'date' in self.config.data_needed[DataSource.KEY_GAMES] else None
        if today != current_date:
            self.data.reset()
            self.config.data_needed[DataSource.KEY_GAMES]['date'] = today

        logging.debug("Updating data, time: %d", self.frame_time)
        api_data = self.data_source.update_data(self.config.data_needed)
        logging.debug("Updated data, time: %d", self.frame_time)

        if api_data[DataSource.KEY_GAMES] is None:
            return

        for game in api_data[DataSource.KEY_GAMES]:
            if 2 < game.game_status < 7 or game.key not in self.data.games:
                # The day schedule already holds everything we need for each
                # game, so no extra per-game request is made here.
                state_change = self.data.update_game(game.key, game, {})
                if GameStateChange.HOME_TEAM_SCORED in state_change \
                        or GameStateChange.AWAY_TEAM_SCORED in state_change \
                        or GameStateChange.PERIOD_END in state_change \
                        or GameStateChange.GAME_END in state_change:

                    logging.info("GameStateChange %d for game %s", state_change, game.key)
#
#
 #                   self.config.data_needed[DataSource.KEY_GAME_STATS_UPDATE]['key'] = game.key
 #                   updated_data = self.data_source.load_game_stats_update(self.config.data_needed[DataSource.KEY_GAME_STATS_UPDATE]['key'],
 #                                                              self.config.data_needed[DataSource.KEY_GAME_STATS_UPDATE]['timestamp'] if 'timestamp' in self.config.data_needed[DataSource.KEY_GAME_STATS_UPDATE] else 0)
#
#                    self.api_data[updated_data[0]] = updated_data[1]

                    self.config.data_needed[DataSource.KEY_GAME_STATS]['key'] = game.key
                    logging.info("Need data for game key %s", game.key)
                    updated_data = self.data_source.load_game_stats(self.config.data_needed[DataSource.KEY_GAME_STATS]['key'])

                    logging.info(updated_data)
                    if updated_data is None:
                        logging.info("updated_data is None")
                        continue
                    elif len(updated_data) > 0:
                        if updated_data[1] is not None and len(updated_data[1]) > 0:
                            logging.info(updated_data[1][-1])
                        else:
                            logging.info("updated_data[1] is None or len = 0")
                            continue
                    else:
                        continue

                    #self.priority_game = self.data.games[game.key]
                    self.data.update_events(game.key, [updated_data[1][-1]])
                    #self.render_state = RenderState.Goal_Light
                    if GameStateChange.HOME_TEAM_SCORED in state_change or GameStateChange.AWAY_TEAM_SCORED in state_change:
                        logging.info("HOME_TEAM_SCORED or AWAY_TEAM_SCORED")
                        self.event_queue.put((self.data.games[game.key], RenderState.Goal_Light))
                    if GameStateChange.PERIOD_END in state_change:
                        logging.info("PERIOD_END")
                        self.event_queue.put((self.data.games[game.key], RenderState.Period_End_Start))
                    if GameStateChange.GAME_END in state_change:
                        logging.info("GAME_END")
                        self.event_queue.put((self.data.games[game.key], RenderState.Game_End_Start))

                logging.debug("Event queue: %s", self.event_queue.queue)

    def render(self):
        logging.debug("Event queue in render: %s", self.event_queue.queue)

        if self.priority_game is not None and self.priority_game != 0:
            self.start_time = time.time()
            logging.debug("Showing priority game")
        elif not self.event_queue.empty():
            logging.debug("Taking next event from queue")
            game, state = self.event_queue.get()
            self.priority_game = game
            self.__enter_state(state)
        elif self.start_time is None or self.display_time <= time.time() - self.start_time:
            logging.debug("Rotating to next game")
            self.current_game = self.data.get_next_item_to_display()
            self.start_time = time.time()

        logging.debug("Render state: %s", self.render_state)
        #logging.info("current game: %d, priority game: %d", self.current_game.game.key if self.current_game is not None else 0, self.priority_game.game.key if self.priority_game is not None else 0)

        if self.render_state == RenderState.Goal_Light\
                or self.render_state == RenderState.Goal_Scorer\
                or self.render_state == RenderState.Goal_Result\
                or self.render_state == RenderState.Goal_Reset:
            self.render_goal()
        elif self.render_state == RenderState.Period_End_Start\
                or self.render_state == RenderState.Period_End:
            self.render_period_end()
        elif self.render_state == RenderState.Game_End_Start\
                or self.render_state == RenderState.Game_End:
            self.render_game_end()
        elif self.render_state == RenderState.Reset:
            self.priority_game = None
            self.start_time = time.time()
            self.__enter_state(RenderState.Game)
            self.render_game()
        else:
            self.render_game()

    def render_game(self):
        renderer = self.renderers[GameRenderer.KEY_GAME_RENDERER]
        renderer.update_data(self.current_game)
        self.__draw(renderer)

    def render_goal(self):

        logging.debug("Rendering goal with state %s", self.render_state)

        if self.render_state == RenderState.Goal_Light:
            self.__draw(self.renderers[AnimationRenderer.KEY_ANIMATION_RENDERER])

            if self.__should_move_to_next_state():
                self.__enter_state(RenderState.Goal_Scorer)
        elif self.render_state == RenderState.Goal_Scorer:
            self.__draw(self.renderers[BoxscoreRenderer.KEY_BOXSCORE_RENDERER])

            if self.__should_move_to_next_state():
                self.__enter_state(RenderState.Goal_Result)
        elif self.render_state == RenderState.Goal_Result:
            renderer = self.renderers[GameRenderer.KEY_GAME_RENDERER]
            renderer.update_data(self.priority_game)
            self.__draw(renderer)

            if self.__should_move_to_next_state():
                self.__enter_state(RenderState.Goal_Reset)
        elif self.render_state == RenderState.Goal_Reset:
            self.priority_game = None
            self.start_time = time.time()
            self.__enter_state(RenderState.Game)

    def render_period_end(self):
        # Show boxscore for period
        logging.debug("Rendering period end")

        renderer = self.renderers[BoxscoreRenderer.KEY_BOXSCORE_RENDERER]
        if self.render_state == RenderState.Period_End_Start:
            renderer.update_data(self.priority_game)
            self.__enter_state(RenderState.Period_End)
        self.__draw(renderer)

        if renderer.all_items_shown():
            self.__enter_state(RenderState.Reset)

    def render_game_end(self):
        # Show boxscore for game
        logging.debug("Rendering game end")

        renderer = self.renderers[BoxscoreRenderer.KEY_BOXSCORE_RENDERER]
        if self.render_state == RenderState.Game_End_Start:
            renderer.update_data(self.priority_game)
            self.__enter_state(RenderState.Game_End)
        self.__draw(renderer)

        if renderer.all_items_shown():
            self.__enter_state(RenderState.Reset)

    def __enter_state(self, state):
        """Switch to a new render state and prepare its renderer once.

        Renderers keep their own timing (animation frame, boxscore page), so
        they are handed their data when the state starts, not on every frame.
        """
        self.render_state = state
        self.state_start_time = time.time()

        if state == RenderState.Goal_Light:
            self.renderers[AnimationRenderer.KEY_ANIMATION_RENDERER].restart()
        elif state == RenderState.Goal_Scorer:
            self.renderers[BoxscoreRenderer.KEY_BOXSCORE_RENDERER].update_data(self.priority_game)

    def __should_move_to_next_state(self):
        return time.time() - self.state_start_time > self.STATE_DISPLAY_TIME

    def __draw(self, renderer):
        """Draw the renderer's content and push it to the display.

        Skipped when the display already shows exactly this content, which is
        most of the time: scores and clocks only change with each data update.
        """
        content_key = renderer.content_key(self.frame_time)
        screen_key = None if content_key is None else (renderer, content_key)
        if screen_key is not None and screen_key == self.screen_key:
            return

        image = Image.new('RGB', (self.width, self.height))
        renderer.render(image, self.frame_time)
        self.render_surface.render(image)

        self.screen_key = screen_key
        self.screen_renderer = renderer

    def __frame_interval(self):
        if self.screen_renderer is not None and self.screen_renderer.animated:
            return self.config.sleep_time
        return max(self.config.sleep_time, self.IDLE_FRAME_INTERVAL)


