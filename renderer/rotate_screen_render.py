import time
from abc import abstractmethod

from PIL import ImageColor

from renderer.renderer import Renderer


class RotateScreenRenderer(Renderer):
    """Shows the items in self.data one after another, display_time seconds each.

    The item on screen follows from the time since update_data(), so asking
    which item is shown has no side effects. With max_total_time set, items
    are shown for less than display_time when needed so that all of them
    together take at most max_total_time seconds.
    """

    def __init__(self, config, max_total_time=None):
        super().__init__(config)

        self.display_time = 5
        self.max_total_time = max_total_time
        self.start_time = None
        # Bumped on every update_data(), so new data with the same item index
        # still counts as new content.
        self._data_version = 0

    @abstractmethod
    def _do_render(self, image, draw, frame_time):
        pass

    def update_data(self, data):
        super().update_data(data)
        self._data_version += 1
        self.start_time = time.time()

    def content_key(self, frame_time):
        return self._data_version, self._current_index(frame_time)

    def all_items_shown(self):
        if not self.data:
            return True
        return time.time() - self.start_time >= self._item_display_time() * len(self.data)

    def _item_display_time(self):
        if self.max_total_time is None:
            return self.display_time
        return min(self.display_time, self.max_total_time / len(self.data))

    def _current_index(self, frame_time):
        if not self.data:
            return None
        elapsed = max(0.0, frame_time - self.start_time)
        return int(elapsed // self._item_display_time()) % len(self.data)

    def _get_item_to_display(self, frame_time):
        index = self._current_index(frame_time)
        return None if index is None else self.data[index]

    #FIXME: correct implementation
    def _draw_page_indicator_scaled(self, draw, current_index):
        color = ImageColor.getcolor('white', 'RGB')
        color_current_item = ImageColor.getcolor('red', 'RGB')
        num_items = len(self.data)
        item_width = self._get_screen_width() / 64
        length = num_items * item_width * 1.5
        small = length > self._get_screen_width() * float(0.6)

        if small:
            length = num_items * item_width

        x = (self._get_screen_width() - length) / 2
        y = self._get_screen_height() - item_width

        size = item_width - 1 if small else item_width

        for i in range(0, num_items):
            draw.rectangle([x, y, x + size, y + size], color if i != current_index else color_current_item)
            x = x + (size + item_width)

    def _draw_page_indicator(self, draw, current_index):
        if self.data is None or len(self.data) == 0:
            return

        color = ImageColor.getcolor('white', 'RGB')
        color_current_item = ImageColor.getcolor('red', 'RGB')
        num_items = len(self.data)
        length = num_items * 3
        small = length > self._get_screen_width() * float(0.6)

        if small:
            length = num_items * 2

        x = (self._get_screen_width() - length) / 2
        y = self._get_screen_height() - 2
        size = 0 if small else 1

        for i in range(0, num_items):
            draw.rectangle([x, y, x + size, y + size], color if i != current_index else color_current_item)
            x = x + (size + 2)

    @staticmethod
    def _get_last_part(text):
        parts = text.split()
        return parts[len(parts) - 1]
