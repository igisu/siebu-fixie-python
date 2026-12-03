import pulp
from datas.Enum import SolveMode, Constraints

class SolverVariables:

    def __init__(self, context, mode):

        self.ctx = context
        self.mode = mode
        self.x = {}

        # pulp変数を作成
        self._build_shift_variables()

        # ----------------------------------------
        # Slack変数を生成
        # ----------------------------------------
        # 割り当て目標回数用スラック変数を作成(優先順位制約のスラック変数)
        self._buildAssignTargetSlacks()

        # 飛び石回避用Slack変数
        self._buildStepstoneSlack()

        # 週勤務日数用Slack変数
        self._buildWeeklyWorkdaySlacks()

        # 能力Ptの不足分・超過分用のSlack変数
        self._buildAbilityPtSlacks()
        
        if mode == SolveMode.RELAXED:
            # 必要リソースSlack変数
            self._buildRequireResourceSlacks()

            # 週勤務時間Slack変数
            self._buildWeeklyWorktimeSlacks()

    # ----------------------------------------
    # シフト変数を生成
    # ----------------------------------------
    def _build_shift_variables(self):

       for staffNo in self.ctx.staffNos:

        for day in range(1, self.ctx.lastDay + 1):

            for pattern in self.ctx.abilityPatterns.get(staffNo, []):

                self.x[staffNo, day, pattern] = pulp.LpVariable(
                    f"x_{staffNo}_{day}_{'_'.join(map(str, pattern))}",
                    cat=pulp.LpBinary
                )

    # ----------------------------------------
    # 割り当て目標回数用スラック変数
    # ----------------------------------------
    def _buildAssignTargetSlacks(self):

        self.assignShortageSlacks = {}
        self.assignExcessSlacks = {}

        for (staff_no, ability_cd), (target, is_fixed) in self.ctx.assignTargets.items():

            if not is_fixed or self.mode == SolveMode.RELAXED:

                key = (staff_no, ability_cd)

                self.assignShortageSlacks[key] = pulp.LpVariable(
                    f"assign_shortage_{staff_no}_{ability_cd}",
                    lowBound=0,
                    cat="Continuous"
                )

                self.assignExcessSlacks[key] = pulp.LpVariable(
                    f"assign_excess_{staff_no}_{ability_cd}",
                    lowBound=0,
                    cat="Continuous"
                )

    # ----------------------------------------
    # 飛び石回避用Slack変数
    # ----------------------------------------
    def _buildStepstoneSlack(self):
        # 飛び石回避用Slack変数を作成
        self.stepstone_slack = {}

        start_day = self.ctx.shiftRequest.dateFrom

        for staff_no in self.ctx.avoidStepStaffs:
        
            for day in range(
                max(-1, start_day - 2),
                self.ctx.lastDay - 1
            ):

                self.stepstone_slack[staff_no, day] = pulp.LpVariable(
                    f"stepstone_{staff_no}_{day}",
                    lowBound=0,
                    cat="Continuous"
                )

    # ----------------------------------------
    # 飛び石回避用Slack変数
    # ----------------------------------------
    def _buildStepstoneSlacks(self):

        for staff_no in self.ctx.avoidStepStaffs:

            for day in range(
                self.ctx.shiftRequest.dateFrom,
                self.ctx.days_in_month - 1
            ):

                # 勤務 → 休み → 勤務
                self.stepstone_slack[staff_no, day] = pulp.LpVariable(
                    f"stepstone_slack_{staff_no}_{day}",
                    lowBound=0,
                    cat="Binary"
                )

                # 休み → 勤務 → 休み
                self.stepstone_work_slack[staff_no, day] = pulp.LpVariable(
                    f"stepstone_work_slack_{staff_no}_{day}",
                    lowBound=0,
                    cat="Binary"
                )

    # ----------------------------------------
    # 週勤務日数用Slack変数
    # ----------------------------------------
    def _buildWeeklyWorkdaySlacks(self):

        self.weekly_workday_slack = {}

        for staff_no in self.ctx.weeklyWorkdayLimits:

            for week_no, days in enumerate(self.ctx.weeks):

                if max(days) < self.ctx.shiftRequest.dateFrom:
                    continue

                self.weekly_workday_slack[staff_no, week_no] = pulp.LpVariable(
                    f"weekly_workday_slack_{staff_no}_{week_no}",
                    lowBound=0,
                    cat="Continuous"
                )

    # ----------------------------------------
    # 必要リソース用Slack変数
    # ----------------------------------------
    def _buildRequireResourceSlacks(self):
        
        self.resourceShortageSlack = {}
        self.resourceExcessSlack = {}

        if not self.ctx.shiftRequest.isConstraintEnabled(Constraints.REQUIRE_RESOURCE.value):
            return

        date_from = self.ctx.shiftRequest.dateFrom

        for ability_cd, day in self.ctx.requiredResources:
        
            if day < date_from:
                continue

            key = (ability_cd, day)

            self.resourceShortageSlack[key] = pulp.LpVariable(
                f"resource_shortage_{ability_cd}_{day}",
                lowBound=0,
                cat="Continuous"
            )

            self.resourceExcessSlack[key] = pulp.LpVariable(
                f"resource_excess_{ability_cd}_{day}",
                lowBound=0,
                cat="Continuous"
            )

    # ----------------------------------------
    # 必要アビリティPt用Slack変数
    # ----------------------------------------
    def _buildAbilityPtSlacks(self):
        
        self.abilityPtSlacks = {}

        if self.ctx.assignMethod != 0:
            return

        start_day = self.ctx.shiftRequest.dateFrom

        for ability_cd, day in self.ctx.requiredAbilityPts:

            if day < start_day:
                continue

            self.abilityPtSlacks[ability_cd, day] = pulp.LpVariable(
                f"ability_pt_slack_{ability_cd}_{day}",
                lowBound=0,
                cat="Continuous"
            )

    # ----------------------------------------
    # 週基準勤務時間
    # ----------------------------------------
    def _buildWeeklyWorktimeSlacks(self):
        
        # 週勤務時間超過Slack
        self.weeklyWorkingTimeSlacks = {}
        
        for staff_no in self.ctx.staffNos:
        
            # 社会保険加入者は対象外
            # if self.ctx.socialInsuranceFlags.get(staff_no, 0) == 1:
            #     continue

            if self.ctx.weeklyStandardWorkingTimes.get(staff_no) is None:
                continue

            for week_start, week_end in self.ctx.rangeOfWeeks:
            
                self.weeklyWorkingTimeSlacks[
                    staff_no, week_start
                ] = pulp.LpVariable(
                    f"weekly_worktime_slack_{staff_no}_{week_start:%Y%m%d}",
                    lowBound=0,
                    cat="Continuous"
                )