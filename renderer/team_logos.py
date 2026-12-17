import os

from PIL import Image


class TeamLogos:
    """Team logos, decoded on first use and kept in memory.

    Decoding a PNG is one of the most expensive things a frame can do on a
    Pi Zero, so every logo is opened from disk only once.
    """

    def __init__(self, logo_dir='logos'):
        self._logo_dir = logo_dir
        self._logos = {}

    def get(self, abbreviation):
        logo = self._logos.get(abbreviation)
        if logo is None:
            path = os.path.join(self._logo_dir, '{}.png'.format(abbreviation))
            with Image.open(path) as image:
                logo = image.convert('RGB')
            self._logos[abbreviation] = logo
        return logo
