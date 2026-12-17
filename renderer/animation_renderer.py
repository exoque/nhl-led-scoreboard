from PIL import Image, ImageSequence

from renderer.renderer import Renderer


class AnimationRenderer(Renderer):
    """Plays an animated GIF without blocking the render loop.

    All frames are decoded once, up front. Each call to render() shows the
    frame that belongs to the time elapsed since restart(); the animation loops.
    """
    KEY_ANIMATION_RENDERER = 'animation_renderer'
    animated = True

    # Used for GIF frames that carry no duration of their own.
    DEFAULT_FRAME_DURATION = 0.1

    def __init__(self, config, image_path):
        super().__init__(config)
        self.frames, self.frame_durations = self._load_frames(image_path)
        self.total_duration = sum(self.frame_durations)
        self.start_time = None

    def restart(self):
        """Start the animation from its first frame on the next render."""
        self.start_time = None

    def content_key(self, frame_time):
        if self.start_time is None:
            return None
        return self._frame_index(frame_time)

    def _do_render(self, image, draw, frame_time):
        if self.start_time is None:
            self.start_time = frame_time

        image.paste(self.frames[self._frame_index(frame_time)])

    def _frame_index(self, frame_time):
        elapsed = (frame_time - self.start_time) % self.total_duration
        for index, duration in enumerate(self.frame_durations):
            if elapsed < duration:
                return index
            elapsed -= duration
        return len(self.frames) - 1

    @classmethod
    def _load_frames(cls, image_path):
        frames = []
        durations = []
        with Image.open(image_path) as animation:
            for frame in ImageSequence.Iterator(animation):
                frames.append(frame.convert('RGB'))
                duration_ms = frame.info.get('duration')
                durations.append(duration_ms / 1000 if duration_ms else cls.DEFAULT_FRAME_DURATION)
        return frames, durations
