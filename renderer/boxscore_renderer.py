from renderer.rotate_screen_render import RotateScreenRenderer


class BoxscoreRenderer(RotateScreenRenderer):
    """Shows goals one after another: time, team, strength, score and players.

    show_period puts the period in front of the goal time ('3/13:06'), for box
    scores that cover more than one period.
    """
    KEY_BOXSCORE_RENDERER = 'boxscore_renderer'
    KEY_GAME_END_BOXSCORE_RENDERER = 'game_end_boxscore_renderer'

    # Minimum gap in pixels between the goal header and the score.
    HEADER_SCORE_GAP = 2

    def __init__(self, config, show_period=False, max_total_time=None):
        super().__init__(config, max_total_time)
        self.show_period = show_period

    def _do_render(self, image, draw, frame_time):
        goal_data = self._get_item_to_display(frame_time)

        if goal_data is None:
            return

        score = "{}-{}".format(goal_data.result.away, goal_data.result.home)
        self._render_left_text(draw, self._build_header_text(goal_data, score), self.text_y_pos)
        self._render_right_text(draw, score, self.text_y_pos)
        self._render_left_text(draw, self._build_player_text(goal_data.scorer), self._move_to_next_line())
        self._render_left_text(draw, self._build_player_text(goal_data.assist1), self._move_to_next_line())
        self._render_left_text(draw, self._build_player_text(goal_data.assist2), self._move_to_next_line())

    def update_data(self, goals):
        """Show the given list of goals, starting with the first."""
        super().update_data(goals)

    def _build_header_text(self, goal, score):
        """Period (if shown), time, team and strength, e.g. '3/19:43 PHI PP'.

        goal.team is the team abbreviation. The strength is left out when the
        line would otherwise run into the score.
        """
        goal_time = goal.time
        period_label = self._period_label(goal) if self.show_period else None
        if period_label:
            # A slash instead of a space keeps the line narrow enough for the
            # strength and the score on a 64 pixel wide screen.
            goal_time = '{}/{}'.format(period_label, goal.time)
        without_strength = '{} {}'.format(goal_time, goal.team)

        if not goal.strength:
            return without_strength

        with_strength = '{} {}'.format(without_strength, goal.strength.upper())
        available_width = self._get_screen_width() - self._get_text_length(None, score) - self.HEADER_SCORE_GAP
        # _render_left_text draws with 1 pixel of padding.
        if 1 + self._get_text_length(None, with_strength) <= available_width:
            return with_strength
        return without_strength

    @staticmethod
    def _period_label(goal):
        """'1' to '3' in regulation, 'OT', '2OT', ... in overtime, 'SO' in a shootout.

        None if the period is unknown.
        """
        if goal.period_type == 'SO':
            return 'SO'
        if goal.period_type == 'OT' or (goal.period is not None and goal.period > 3):
            overtime = goal.period - 3 if goal.period is not None else 1
            return 'OT' if overtime <= 1 else '{}OT'.format(overtime)
        return None if goal.period is None else str(goal.period)

    def _build_player_text(self, player):
        if player is None:
            return ""
        name = self._get_last_part(player.full_name)
        return name if player.season_total is None else "{} ({})".format(name, player.season_total)
