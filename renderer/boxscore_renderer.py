from renderer.rotate_screen_render import RotateScreenRenderer


class BoxscoreRenderer(RotateScreenRenderer):
    """Shows goals one after another: time, team, strength, score and players."""
    KEY_BOXSCORE_RENDERER = 'boxscore_renderer'

    def __init__(self, config):
        super().__init__(config)

    def _do_render(self, image, draw, frame_time):
        goal_data = self._get_item_to_display(frame_time)

        if goal_data is None:
            return

        # goal_data.team is the team abbreviation, e.g. 'MTL'.
        self._render_left_text(draw, "{} {} {}".format(goal_data.time, goal_data.team, (goal_data.strength or "").upper()), self.text_y_pos)
        self._render_right_text(draw, "{}-{}".format(goal_data.result.away, goal_data.result.home), self.text_y_pos)
        self._render_left_text(draw, self._build_player_text(goal_data.scorer), self._move_to_next_line())
        self._render_left_text(draw, self._build_player_text(goal_data.assist1), self._move_to_next_line())
        self._render_left_text(draw, self._build_player_text(goal_data.assist2), self._move_to_next_line())

    def update_data(self, goals):
        """Show the given list of goals, starting with the first."""
        super().update_data(goals)

    def _build_player_text(self, player):
        if player is None:
            return ""
        name = self._get_last_part(player.full_name)
        return name if player.season_total is None else "{} ({})".format(name, player.season_total)
