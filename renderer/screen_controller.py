import time

from queue import Queue

from PIL import Image

from data.data_updater import DataUpdater
from data.game import GameStateChange
from renderer.animation_renderer import AnimationRenderer
from renderer.boxscore_renderer import BoxscoreRenderer
from renderer.game_renderer import GameRenderer
from renderer.screen_config import ScreenConfig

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
        self.data_updater = DataUpdater(data_source, config)
        # Date of the schedule currently held in self.data; None before the
        # first fetch.
        self.games_date = None
        self.display_time = 5
        self.start_time = None
        self.current_game = None
        self.priority_game = None
        # Goals the box score shows for the event of priority_game.
        self.priority_goals = []
        self.render_state = RenderState.Game
        self.state_start_time = time.time()
        self.event_queue = Queue()

    def run(self):
        self.data_updater.start()

        while True:
            self.frame_time = time.time()
            self.__apply_data_update()

            # Nothing to show until the first schedule fetch has finished.
            if self.games_date is not None:
                self.render()

            time.sleep(self.__frame_interval())

    def __apply_data_update(self):
        """Take the newest schedule from the data updater and react to changes."""
        update = self.data_updater.take_update()
        if update is None:
            return

        if update.date != self.games_date:
            self.data.reset()
            self.games_date = update.date

        if update.games is None:
            return

        if self.current_game is None:
            # Show the first game right away instead of waiting for the rotation.
            self.start_time = None

        for game in update.games:
            if 2 < game.game_status < 7 or game.key not in self.data.games:
                self.__apply_game(game)

        logging.debug("Event queue: %s", self.event_queue.queue)

    def __apply_game(self, game):
        state_change = self.data.update_game(game.key, game, {})
        if not (GameStateChange.HOME_TEAM_SCORED in state_change
                or GameStateChange.AWAY_TEAM_SCORED in state_change
                or GameStateChange.PERIOD_END in state_change
                or GameStateChange.GAME_END in state_change):
            return

        logging.info("GameStateChange %d for game %s", state_change, game.key)

        data_game = self.data.games[game.key]
        goals = game.goals
        if GameStateChange.HOME_TEAM_SCORED in state_change or GameStateChange.AWAY_TEAM_SCORED in state_change:
            self.__queue_event(data_game, RenderState.Goal_Light, goals[-1:])
        if GameStateChange.PERIOD_END in state_change:
            period_goals = [goal for goal in goals if goal.period == game.period_number]
            self.__queue_event(data_game, RenderState.Period_End_Start, period_goals)
        if GameStateChange.GAME_END in state_change:
            self.__queue_event(data_game, RenderState.Game_End_Start, goals)

    def __queue_event(self, data_game, state, goals):
        """Queue a screen sequence for a game event, with the goals its box score shows.

        Events without any goal to show are skipped.
        """
        if not goals:
            logging.info("No goals to show for %s in game %s", state.name, data_game.game.key)
            return
        logging.info("Queueing %s for game %s with %d goal(s)", state.name, data_game.game.key, len(goals))
        self.event_queue.put((data_game, state, goals))

    def render(self):
        logging.debug("Event queue in render: %s", self.event_queue.queue)

        if self.priority_game is not None and self.priority_game != 0:
            self.start_time = time.time()
            logging.debug("Showing priority game")
        elif not self.event_queue.empty():
            logging.debug("Taking next event from queue")
            game, state, goals = self.event_queue.get()
            self.priority_game = game
            self.priority_goals = goals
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
            renderer.update_data(self.priority_goals)
            self.__enter_state(RenderState.Period_End)

        # Checked before drawing: once every goal was shown, the rotation
        # would wrap around and flash the first goal again.
        if renderer.all_items_shown():
            self.__enter_state(RenderState.Reset)
            return
        self.__draw(renderer)

    def render_game_end(self):
        # Show boxscore for game
        logging.debug("Rendering game end")

        renderer = self.renderers[BoxscoreRenderer.KEY_GAME_END_BOXSCORE_RENDERER]
        if self.render_state == RenderState.Game_End_Start:
            renderer.update_data(self.priority_goals)
            self.__enter_state(RenderState.Game_End)

        # Checked before drawing: once every goal was shown, the rotation
        # would wrap around and flash the first goal again.
        if renderer.all_items_shown():
            self.__enter_state(RenderState.Reset)
            return
        self.__draw(renderer)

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
            self.renderers[BoxscoreRenderer.KEY_BOXSCORE_RENDERER].update_data(self.priority_goals)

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


