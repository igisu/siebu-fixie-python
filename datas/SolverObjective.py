import random
import pulp
from datas.Enum import SolveMode

class SolverObjective:

    def __init__(self, context, variables, mode):
        self.ctx = context
        self.vars = variables
        self.mode = mode

    # ----------------------------------------
    # 目的関数を構築する
    # ----------------------------------------
    def build(self):

        objective = self._random_cost()

        # 割当目標からのずれをペナルティとして追加
        # 比率は大事なので100をかけておく
        objective += self._build_assign_target_cost() * 100

        # 飛び石ペナルティ
        objective += self._buildStepstonePenalty()

        # 週勤務日数未達ペナルティ
        objective += self._buildWeeklyWorkdayPenalty()

        # 必要アビリティPtペナルティ
        objective += self._buildAbilityPtPenalty()

        # 兼務をできるだけ減らす
        objective += self.buildMultiWorkPenalty() * 100

        # 制約緩和時のペナルティ
        if self.mode == SolveMode.RELAXED:
            
            # 必要リソースペナルティ
            objective += self._buildResourcePenalty() * 100

            # 週勤務時間のペナルティ
            objective += self._buildWeeklyWorktimePenalty()

        return objective

    # ----------------------------------------
    # ランダムコストをつけつつ目的関数を作成
    # ----------------------------------------
    def _random_cost(self):

        return pulp.lpSum(
            random.random() * var
            for (staff_no, day, pattern), var
            in self.vars.x.items()
            if pattern != (0,)
        )

    # ----------------------------------------
    # 割り当て目標回数に関するコスト関数(優先順位・比率制約共通)
    # ----------------------------------------
    def _build_assign_target_cost(self):

        assign_penalty = (
            pulp.lpSum(self.vars.assignShortageSlacks.values())
            + pulp.lpSum(self.vars.assignExcessSlacks.values())
        )

        return assign_penalty

    # ----------------------------------------
    # 飛び石回避用コスト関数
    # ----------------------------------------
    def _buildStepstonePenalty(self):

        return pulp.lpSum(
            self.vars.stepstone_slack.values()
        )

    # ----------------------------------------
    # 週勤務日数未達ペナルティ
    # ----------------------------------------
    def _buildWeeklyWorkdayPenalty(self):
        weekly_workday_penalty = pulp.lpSum(
            self.vars.weekly_workday_slack.values()
        )

        return weekly_workday_penalty

    # ----------------------------------------
    # 日勤務日数ペナルティ
    # ----------------------------------------
    def buildMultiWorkPenalty(self):

        return pulp.lpSum(
            (len(pattern) - 1) * self.vars.x[staff_no, day, pattern]
            for staff_no in self.ctx.staffNos
            for day in range(
                self.ctx.shiftRequest.dateFrom,
                self.ctx.lastDay + 1
            )
            for pattern in self.ctx.abilityPatterns[staff_no]
            if pattern != (0,)
        )

    # ----------------------------------------
    # 必要リソースペナルティ
    # ----------------------------------------
    def _buildResourcePenalty(self):
        resource_penalty = (
            pulp.lpSum(self.vars.resourceShortageSlack.values())
            + pulp.lpSum(self.vars.resourceExcessSlack.values())
        )
        return resource_penalty

    # ----------------------------------------
    # 必要アビリティPtペナルティ
    # ----------------------------------------
    def _buildAbilityPtPenalty(self):
        ability_pt_penalty = pulp.lpSum(
            self.vars.abilityPtSlacks.values()
        )
        return ability_pt_penalty

    # ----------------------------------------
    # 週勤務時間のペナルティ
    # ----------------------------------------
    def _buildWeeklyWorktimePenalty(self):
        return pulp.lpSum(
            self.vars.weeklyWorkingTimeSlacks.values()
        )