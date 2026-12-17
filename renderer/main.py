import time

from data.game_data import Data
from data.data_source import DataSource
from data.data_source_nhl import DataSourceNhl
from renderer.animation_renderer import AnimationRenderer
from renderer.boxscore_renderer import BoxscoreRenderer
from renderer.game_day_renderer import GameDayRenderer
from renderer.game_renderer import GameRenderer
from renderer.page_indicator_renderer import PageIndicatorRenderer
from renderer.renderer_config import RendererConfig
from renderer.screen_config import ScreenConfig
from renderer.screen_controller import ScreenController
from renderer.scrolling_text_renderer import ScrollingTextRenderer


class MainRenderer:
    # Seconds the game-end box score may take for all goals together.
    GAME_END_BOXSCORE_TIME = 15

    def __init__(self, render_surface, config):
        self.render_surface = render_surface
        self.config = config
        self.screen_config = ScreenConfig("64x32_config", time.time())
        self.data_source = DataSourceNhl(self.config)
        self.renderers = {}
        self.screen_controller = ScreenController(config, render_surface, self.data_source, Data(), self.renderers)
        self.data = {}

    def render(self):
        while True:
            updated_data = self.data_source.load_teams()
            if updated_data is None:
                time.sleep(10)
            else:
                break

        self.data[updated_data[0]] = updated_data[1]
        self.renderers[GameRenderer.KEY_GAME_RENDERER] = self.__init_game_renderer()
        self.renderers[BoxscoreRenderer.KEY_BOXSCORE_RENDERER] = self.__init_boxscore_renderer()
        self.renderers[BoxscoreRenderer.KEY_GAME_END_BOXSCORE_RENDERER] = self.__init_game_end_boxscore_renderer()
        self.renderers[AnimationRenderer.KEY_ANIMATION_RENDERER] = self.__init_animation_renderer()
        self.renderers[PageIndicatorRenderer.KEY_PAGE_INDICATOR_RENDERER] = self.__init_page_indicator_renderer()

        self.screen_controller.run()

    def __init_boxscore_renderer(self):
        return BoxscoreRenderer(self._get_renderer_config())

    def __init_game_end_boxscore_renderer(self):
        # Covers the whole game, so each goal shows its period.
        return BoxscoreRenderer(self._get_renderer_config(), show_period=True,
                                max_total_time=self.GAME_END_BOXSCORE_TIME)

    def __init_game_day_renderer(self):
        teams = self.data[DataSource.KEY_TEAMS]
        return GameDayRenderer(teams, self._get_renderer_config())

    def __init_game_renderer(self):
        teams = self.data[DataSource.KEY_TEAMS]
        return GameRenderer(teams, self._get_renderer_config())

    def __init_scrolling_text_renderer(self):
        return ScrollingTextRenderer("This is a really long text which doesn't fit on the screen so it has to be scrolled.",
                                     self._get_renderer_config())

    def __init_animation_renderer(self):
        return AnimationRenderer(self._get_renderer_config(), "Assets/goal_light_animation.gif")

    def __init_page_indicator_renderer(self):
        return PageIndicatorRenderer(self._get_renderer_config())

    def _get_renderer_config(self):
        return RendererConfig(self.screen_config, self.config)
