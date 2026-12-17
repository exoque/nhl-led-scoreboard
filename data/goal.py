class Goal:
    def __init__(self, time, team, kind, strength, scorer, assist1, assist2, goalie, result, period=None, period_type=None):
        self.time = time
        # Period number the goal was scored in (1-3, 4+ for overtime) and the
        # API's period type: 'REG', 'OT' or 'SO'.
        self.period = period
        self.period_type = period_type
        self.team = team
        self.kind = kind
        self.strength = strength
        self.scorer = scorer
        self.assist1 = assist1
        self.assist2 = assist2
        self.goalie = goalie
        self.result = result

    def __repr__(self):
        return "Goal[P{} {}, {}, {}, {}, {}, {}, {}, {}]".format(self.period, self.time, self.team, self.kind, self.strength, self.scorer, self.assist1, self.assist2, self.goalie)
