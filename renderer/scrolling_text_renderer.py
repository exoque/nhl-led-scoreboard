import time
from math import ceil

from renderer.renderer import Renderer

import logging


class ScrollingTextRenderer(Renderer):
    animated = True

    def __init__(self, data, config, scroll_speed=5, text_y_pos_init=10):
        super().__init__(config)
        logging.debug(data)
        self.data = data
        self.scroll_speed = scroll_speed
        self.x_pos = self._get_screen_width()
        self.frame_time = None
        self.text_y_pos_init = text_y_pos_init

    def _do_render(self, image, draw, frame_time):
        scroll_distance = 0
        self._render_text(draw, self.data, self.x_pos, self.text_y_pos)

        length = self._get_text_length(None, self.data)
        if length + self.x_pos + self.scroll_speed < 0:
            self.x_pos = self._get_screen_width() + self.scroll_speed
        else:

            if self.frame_time is not None:
                time_delta = time.time() - self.frame_time
                scroll_distance = ceil(time_delta * self.scroll_speed)
                logging.debug("time_delta: %s, scroll_distance: %s", time_delta, scroll_distance)
                self.frame_time = time.time()
            else:
                self.frame_time = time.time()

            self.x_pos = self.x_pos - scroll_distance

            logging.debug("x_pos: %s", self.x_pos)

    def is_finished(self):
        return self.x_pos + self._get_text_length(None, self.data) + self.scroll_speed < 0

    def update_data(self, data):
        super().update_data(data)
        self.x_pos = self._get_screen_width()

