import unicodedata
from abc import ABC, abstractmethod
from math import floor

from PIL import ImageFont, ImageDraw

from utils import center_text, right_text


def strip_accents(text):
    """'Lafrenière' -> 'Lafreniere'. The pixel fonts have no accented letters."""
    decomposed = unicodedata.normalize('NFKD', text)
    return ''.join(char for char in decomposed if not unicodedata.combining(char))


class Renderer(ABC):
    """Draws one kind of screen onto an image.

    Renderers only draw; the ScreenController decides when a frame is needed
    and pushes it to the display.
    """

    # True for renderers whose content moves on its own (animations, scrolling
    # text). The screen controller runs at full frame rate while they are shown.
    animated = False

    def __init__(self, config):
        self.config = config
        self.font = ImageFont.truetype("fonts/score_large.otf", floor(self.config.screen_config.height / 2))
        self.font_mini = ImageFont.truetype("fonts/04B_24__.TTF", floor(self.config.screen_config.height / 4))
        self.text_color = (255, 255, 255)
        self.text_y_pos_init = 0
        self.text_y_pos = 0
        self.data = None

    def render(self, image, frame_time):
        self.text_y_pos = self.text_y_pos_init
        draw = ImageDraw.Draw(image)
        self._do_render(image, draw, frame_time)

    def update_data(self, data):
        self.data = data

    def content_key(self, frame_time):
        """Describe what render() would draw at frame_time.

        Return a hashable value that changes whenever the drawn image would
        change; the screen controller skips drawing while it stays the same.
        Return None to be drawn on every frame.
        """
        return None

    @abstractmethod
    def _do_render(self, image, draw, frame_time):
        pass

    def _render_center_text(self, draw, text, y, font=None):
        x = center_text(self._get_text_length(font, text), self._get_center())
        self._render_text(draw, text, x, y, font)

    def _render_left_text(self, draw, text, y, padding=1, font=None):
        self._render_text(draw, text, padding, y, font)

    def _render_right_text(self, draw, text, y, font=None):
        x = right_text(self._get_text_length(font, text), self._get_screen_width())
        self._render_text(draw, text, x, y, font)

    def _render_text(self, draw, text, x, y, font=None):
        draw.multiline_text((x, y), strip_accents(str(text)), fill=self.text_color,
                            font=self.__get_font(font),
                            align="center")

    def _get_text_length(self, font, text):
        font = self.__get_font(font)
        text = strip_accents(str(text))
        # getbbox exists from Pillow 8 on. The Pi runs Raspbian Buster's
        # Pillow 5.4, which only has getsize.
        if hasattr(font, 'getbbox'):
            return font.getbbox(text)[2]
        return font.getsize(text)[0]

    def _get_center(self):
        return self._get_screen_width() / 2

    def __get_font(self, font):
        return self.font_mini if font is None else font

    def _get_screen_width(self):
        return self.config.screen_config.width

    def _get_screen_height(self):
        return self.config.screen_config.height

    def _move_to_next_line(self):
        self.text_y_pos = self.text_y_pos + (self._get_screen_height() / 4)
        return self.text_y_pos

    def _get_line_height(self):
        return self._get_screen_height() / 4
