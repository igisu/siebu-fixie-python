from datetime import timedelta, date
import pulp
from datas.Util import Util
import datetime
from setting.Settings import Settings
from datas.Enum import SolveMode, Constraints
from flask import jsonify

class SolverConstraints:

    def __init__(self, model, context, variables, mode):

        self.model = model
        self.ctx = context
        self.vars = variables
        self.mode = mode

    # ----------------------------------------
    # 全制約を追加する
    # ----------------------------------------    
    def add_all(self):
        # modeがRelaxedになっているときには、必要リソースと週勤務日数にslackを追加
        # 割り当て比、飛び石、週勤務日数のほか、優先順の場合は必要能力PTにもslackを追加
        self.addFundamental()
        self.addAvoidStepstoneConstraint()
        if self.ctx.assignMethod == 0:
            self.addRequiredAbilityPtConstraint()
        self.addFixedShiftConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.REQUIRE_RESOURCE.value):
            self.addRequiredResourceConstraint()

        # 成約の色付け
        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.WEEKLY_WORKING_TIME.value):
            self.addWeeklyWorkingTimeConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.CONSECUTIVE_WORK_LIMIT.value):
            self.addConsecutiveWorkConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.FIXED_HOLIDAY.value):
            self.addFixedHolidayConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.REQUESTED_HOLIDAY.value):
            self.addRequestedHolidayConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.EXCLUSION.value):
            self.addExclusionConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.DAILY_WORK_LIMIT.value):
            self.addDailyWorkLimitConstraint()

        if self.ctx.shiftRequest.isConstraintEnabled(Constraints.WEEKLY_WORKDAY.value):
            self.addWeeklyWorkdayConstraint()

        
        # 割当方式による分岐
        if self.ctx.assignMethod == 0:
            # 優先順位方式
            self.addAssignTargetConstraints()
    
        elif self.ctx.assignMethod == 1:
            # 比率方式
            self.addAssignRateConstraint()

    # ----------------------------------------
    # 基本制約（1日1勤務パターン）
    # ----------------------------------------
    def addFundamental(self):

        # シングルモードの場合には、各能力のどれかにあてはめられる。
        # マルチモードの場合には、各パターンのどれかにあてはめられる
        for staff_no, patterns in self.ctx.abilityPatterns.items():

            for day in range(1, self.ctx.lastDay + 1):

                self.model += (
                    pulp.lpSum(
                        self.vars.x[staff_no, day, pattern]
                        for pattern in patterns
                    ) == 1
                )

    # ----------------------------------------
    # すでにほかのシフトタイプで勤務されていれば0を返し、そうでなければ休日の決定変数を返す
    # ----------------------------------------
    def _holiday(self, staff_no, day):

        # 前月の日付
        if day <= 0:
            previous_day = self.ctx.previousMonthLastday + day
    
            return int(
                previous_day not in self.ctx.previousMonthWorkDates.get(
                    staff_no, set()
                )
            )
    
        # 当月の編集開始日より前
        if day < self.ctx.shiftRequest.dateFrom:
        
            pattern = self.ctx.fixedPatterns.get(
                (staff_no, day),
                (0,)
            )
    
            return int(pattern == (0,))
    
        # 今回生成するシフト
        return self.vars.x[staff_no, day, (0,)]

    # ----------------------------------------
    # 飛び石回避制約
    # ----------------------------------------
    def addAvoidStepstoneConstraint(self):

        start_day = self.ctx.shiftRequest.dateFrom

        for staff_no in self.ctx.avoidStepStaffs:

            for day in range(
                max(-1, start_day - 2),
                self.ctx.lastDay - 1
            ):

                h1 = self._holiday(staff_no, day)
                h2 = self._holiday(staff_no, day + 1)
                h3 = self._holiday(staff_no, day + 2)

                # SolverVariablesで生成済みのSlack
                slack = self.vars.stepstone_slack[staff_no, day]

                # 勤務 → 休み → 勤務
                self.model += (
                    (1 - h1) + h2 + (1 - h3) <= 2 + slack
                )

                # 休み → 勤務 → 休み
                self.model += (
                    h1 + (1 - h2) + h3 <= 2 + slack
                )

    # ----------------------------------------
    # 週勤務日数制約
    # FIXME この制約では、既存の勤務(他のシフトタイプでの勤務)がpreviousが超えていた場合に、必ずInfeasibleとなる
    # ----------------------------------------
    def addWeeklyWorkdayConstraint(self):

        for staff_no, limit in self.ctx.weeklyWorkdayLimits.items():

            for week_no, days in enumerate(self.ctx.weeks):

                # 編集開始日より前は再計算しない
                if max(days) < self.ctx.shiftRequest.dateFrom:
                    continue

                # 第1週のみ前月末の勤務日数を考慮
                previous = (
                    self.ctx.previousMonthWorkdays.get(staff_no, 0)
                    if week_no == 0 else 0
                )

                # 他シフトタイプの勤務も含めた勤務日数
                workdays = pulp.lpSum(
                    1 - self._holiday(staff_no, day)
                    for day in days
                )

                # 前月の内容がlimitを超えていたらlimitに抑えておく
                previous = min(previous, limit)

                # Slack変数を取得
                slack = self.vars.weekly_workday_slack[staff_no, week_no]

                # 週勤務日数制約
                self.model += (
                    workdays + previous + slack <= limit,
                    f"WeeklyWorkday_{staff_no}_{week_no}"
                )

    # ----------------------------------------
    # 曜日ごとの休日制約
    # ----------------------------------------
    def addFixedHolidayConstraint(self):
    
        # スタッフごとの固定休曜日を回す
        for staff_no, holidays in self.ctx.fixedHolidays.items():
        
            for day in range(
                self.ctx.shiftRequest.dateFrom,
                self.ctx.lastDay + 1
            ):
    
                day_of_week = self.ctx.dayOfWeeks[day]
    
                if day_of_week not in holidays:
                    continue
                
                self.model += (
                    self.vars.x[staff_no, day, (0,)] == 1
                )


    # ----------------------------------------
    # 1日あたりの最大勤務回数制約
    # ----------------------------------------
    def addDailyWorkLimitConstraint(self):
    
        for staff_no, limit in self.ctx.dailyWorkLimits.items():
        
            patterns = self.ctx.abilityPatterns[staff_no]

            for day in range(
                self.ctx.shiftRequest.dateFrom,
                self.ctx.lastDay + 1
            ):

                # 他シフトタイプの登録済み勤務回数を取得
                assigned = self.ctx.assignedWorkCounts.get(
                    (staff_no, day), 0
                )

                # 今回のシフトで割り当てる勤務回数
                new_work_count = pulp.lpSum(
                    len(pattern) * self.vars.x[staff_no, day, pattern]
                    for pattern in patterns
                    if pattern != (0,)
                )

                self.model += (
                    assigned + new_work_count <= limit
                )

    # ----------------------------------------
    # 希望休制約
    # ----------------------------------------
    def addRequestedHolidayConstraint(self):

        date_from = self.ctx.shiftRequest.dateFrom or 1

        for staff_no, days in self.ctx.requestedHolidays.items():

            for day in days:
            
                if day < date_from:
                    continue
            
                self.model += (
                    self.vars.x[staff_no, day, (0,)] == 1
                )

    # ----------------------------------------
    # 必要リソース制約
    # ----------------------------------------
    def addRequiredResourceConstraint(self):

        date_from = self.ctx.shiftRequest.dateFrom

        for (ability_cd, day), required in self.ctx.requiredResources.items():

            if day < date_from:
                continue

            assigned = pulp.lpSum(
                self.vars.x[staff_no, day, pattern]
                for staff_no, patterns in self.ctx.abilityPatterns.items()
                for pattern in patterns
                if ability_cd in pattern
            )

            if self.mode == SolveMode.RELAXED:

                key = (ability_cd, day)

                shortage = self.vars.resourceShortageSlack[key]
                excess = self.vars.resourceExcessSlack[key]

                self.model += (
                    assigned + shortage - excess == required,
                    f"RequiredResource_{ability_cd}_{day}"
                )

            else:

                self.model += (
                    assigned == required,
                    f"RequiredResource_{ability_cd}_{day}"
                )

    # ----------------------------------------
    # 必要能力Ptに関する制約
    # ----------------------------------------
    def addRequiredAbilityPtConstraint(self):

        start_day = self.ctx.shiftRequest.dateFrom

        for (ability_cd, day), required_pt in self.ctx.requiredAbilityPts.items():

            if day < start_day:
                continue

            total_pt = pulp.lpSum(
                self.vars.x[staff_no, day, pattern]
                * self.ctx.staffAbilityPts.get((staff_no, ability_cd), 0)

                for staff_no, patterns in self.ctx.abilityPatterns.items()
                for pattern in patterns
                if ability_cd in pattern
            )

            # 同じスラックで不足と超過を表し、目的関数で絶対差を最小化する。
            deviation = self.vars.abilityPtSlacks[ability_cd, day]

            self.model += (
                total_pt + deviation >= required_pt,
                f"RequiredAbilityPt_{ability_cd}_{day}"
            )
            self.model += (
                total_pt - deviation <= required_pt,
                f"ExcessAbilityPt_{ability_cd}_{day}"
            )

    # ----------------------------------------
    # 対象スタッフ、対象日の勤務済み判定
    # ----------------------------------------
    def _is_working(self, staff_no, target_date):

        # 前月の確定済み勤務
        if target_date.month != self.ctx.shiftRequest.month:
            return int(
                (staff_no, target_date) in self.ctx.previousWorkdays
            )

        day = target_date.day

        # 他シフトタイプで勤務済み
        if self.ctx.assignedWorkCounts.get((staff_no, day), 0) > 0:
            return 1

        # 編集開始日より前
        if day < self.ctx.shiftRequest.dateFrom:
            return int(
                (staff_no, day) in self.ctx.fixedWorkdays
            )

        # 今回生成するシフトの勤務状態
        return 1 - self.vars.x[staff_no, day, (0,)]

    # ----------------------------------------
    # 連続勤務日数制約
    # ----------------------------------------
    def addConsecutiveWorkConstraint(self):

        request = self.ctx.shiftRequest

        date_from = request.dateFrom

        month_start = Util.get_first_day(request.shift_ym)
        month_end = Util.get_last_day(request.shift_ym)

        # 最初の評価対象は編集開始日を含む6日間
        start = max(
            month_start - timedelta(days=5),
            datetime.date(self.ctx.year, self.ctx.month, date_from) - timedelta(days=5)
        )

        # 6日間の開始日を順に進める
        while start + timedelta(days=5) <= month_end:

            days = [
                start + timedelta(days=i)
                for i in range(6)
            ]

            for staff_no in self.ctx.abilityPatterns:

                workdays = pulp.lpSum(
                    self._is_working(staff_no, day)
                    for day in days
                )

                self.model += workdays <= 5

            start += timedelta(days=1)

    # ----------------------------------------
    # スタッフ相性制約
    # ----------------------------------------
    def addExclusionConstraint(self):

        date_from = self.ctx.shiftRequest.dateFrom

        patterns_by_staff = self.ctx.abilityPatterns

        for staff_a, staff_b in self.ctx.exclusionPairs:

            # 今回のシフト生成対象に存在しないスタッフは除外
            if staff_a not in patterns_by_staff:
                continue

            if staff_b not in patterns_by_staff:
                continue

            for day in range(date_from, self.ctx.lastDay + 1):

                self.model += (
                    (1 - self.vars.x[staff_a, day, (0,)])
                    + (1 - self.vars.x[staff_b, day, (0,)])
                    <= 1
                )


    # ----------------------------------------
    # 編集開始日前のシフト固定制約
    # ----------------------------------------
    def addFixedShiftConstraint(self):

        date_from = self.ctx.shiftRequest.dateFrom

        if date_from <= 1:
            return

        for staff_no, patterns in self.ctx.abilityPatterns.items():

            for day in range(1, date_from):

                # 保存済みの勤務パターン
                fixed_pattern = self.ctx.fixedPatterns.get(
                    (staff_no, day),
                    (0,)
                )

                # 保存済みの勤務パターンを選択
                for pattern in patterns:

                    self.model += (
                        self.vars.x[staff_no, day, pattern]
                        == int(pattern == fixed_pattern)
                    )

    # ----------------------------------------
    # 優先度付きの割り当て目標回数制約
    # ----------------------------------------
    def addAssignTargetConstraints(self):

        start_day = self.ctx.shiftRequest.dateFrom

        for (staff_no, ability_cd), (target, _) in self.ctx.assignTargets.items():

            patterns = self.ctx.abilityPatterns.get(
                staff_no, []
            )

            # 当該能力を含むパターン
            target_patterns = [
                pattern
                for pattern in patterns
                if ability_cd in pattern
            ]

            # 対象期間の割当回数
            assigned_count = pulp.lpSum(
                self.vars.x[staff_no, day, pattern]
                for day in range(start_day, self.ctx.lastDay + 1)
                for pattern in target_patterns
            )

            shortage = self.vars.assignShortageSlacks[
                staff_no, ability_cd
            ]

            excess = self.vars.assignExcessSlacks[
                staff_no, ability_cd
            ]

            self.model += (
                assigned_count + shortage - excess == target,
                f"AssignTarget_{staff_no}_{ability_cd}"
            )

    # ----------------------------------------
    # 割り当て比率による制約
    # ----------------------------------------
    def addAssignRateConstraint(self):

        for (staff_no, ability_cd), (target, is_fixed) in self.ctx.assignTargets.items():
            

            patterns = [
                pattern
                for pattern in self.ctx.abilityPatterns[staff_no]
                if ability_cd in pattern
            ]
    
            assigned = pulp.lpSum(
                self.vars.x[staff_no, day, pattern]
                for day in range(1, self.ctx.lastDay + 1)
                for pattern in patterns
            )
    
            # 固定回数指定かつSTRICTモードの場合のみ厳守
            if is_fixed and self.mode == SolveMode.STRICT:
            
                self.model += (
                    assigned == target,
                    f"AssignFixed_{staff_no}_{ability_cd}"
                )
    
            else:
            
                shortage = self.vars.assignShortageSlacks[
                    staff_no, ability_cd
                ]
    
                excess = self.vars.assignExcessSlacks[
                    staff_no, ability_cd
                ]
    
                self.model += (
                    assigned + shortage - excess == target,
                    f"AssignRate_{staff_no}_{ability_cd}"
                )

    # ----------------------------------------
    # 予定勤務時間を取得(パターン) = 予定勤務時間
    # ----------------------------------------    
    def _get_planned_work_time(self, pattern):

        if pattern == (0,):
            return 0.0

        shift_type_cd = self.ctx.shiftRequest.shiftTypeCd

        return sum(
            self.ctx.plannedWorkTimes.get(
                (shift_type_cd, ability_cd), 0.0
            )
            for ability_cd in pattern
        )

    # ----------------------------------------
    # 週基準勤務時間制約の追加
    # ----------------------------------------
    def addWeeklyWorkingTimeConstraint(self):

        year = self.ctx.shiftRequest.year
        month = self.ctx.shiftRequest.month
        date_from = self.ctx.shiftRequest.dateFrom

        today = date.today()

        attendance_flg = Settings.attendanceIntegrationFlg

        for staff_no in self.ctx.staffNos:

            # 社会保険加入者は対象外
            # if self.ctx.socialInsuranceFlags.get(staff_no, 0) == 1:
            #     continue

            weekly_limit = self.ctx.weeklyStandardWorkingTimes.get(staff_no)

            # 周期旬勤務時間が未設定のスタッフは対象外
            if weekly_limit is None:
                continue

            weekly_limit = float(weekly_limit)

            for week_start, week_end in self.ctx.rangeOfWeeks:

                fixed_minutes = 0

                if attendance_flg:
                    actual_time = self.ctx.actualWeeklyWorkTimes.get(
                        (staff_no, week_start), 0.0
                    )
                    fixed_minutes = Util.convertToMinutes(actual_time)

                planned_terms = []

                current_date = week_start

                while current_date <= week_end:

                    # ----------------------------------------
                    # 実働・予定の採用判定
                    # ----------------------------------------

                    # システム日より前は予定勤務時間を計上しない
                    if current_date < today:
                        current_date += timedelta(days=1)
                        continue

                    # システム日の判定
                    if current_date == today and attendance_flg:

                        ym = current_date.strftime("%Y%m")

                        # システム日に勤務時間があるか？
                        today_work_exists = bool(
                            self.ctx.todayWorkExists.get(
                                (staff_no, ym), 0
                            )
                        )

                        # 当日の実働が存在する場合は予定を計上しない
                        if today_work_exists:
                            current_date += timedelta(days=1)
                            continue

                    # ----------------------------------------
                    # 当月の予定勤務時間
                    # ----------------------------------------
                    if current_date.year == year and current_date.month == month:

                        day = current_date.day

                        existing_time = self.ctx.existingDailyPlannedWorkTimes.get(
                            (staff_no, current_date), 0.0
                        )

                        if day < date_from:

                            # 既に決まっているシフトの予定勤務時間を足す
                            pattern = self.ctx.fixedPatterns.get(
                                (staff_no, day), (0,)
                            )

                            # 既に決まっているシフトの予定勤務時間 + 他シフトの予定勤務時間
                            fixed_minutes += Util.convertToMinutes(self._get_planned_work_time(pattern))
                            fixed_minutes += Util.convertToMinutes(existing_time)

                        else:

                            for pattern in self.ctx.abilityPatterns[staff_no]:

                                # 他シフトタイプの既存予定勤務時間
                                fixed_minutes += Util.convertToMinutes(existing_time)

                                # 今回生成するシフトの予定勤務時間
                                for pattern in self.ctx.abilityPatterns[staff_no]:
                                
                                    work_minutes = Util.convertToMinutes(
                                        self._get_planned_work_time(pattern)
                                    )

                                    planned_terms.append(
                                        self.vars.x[staff_no, day, pattern] * work_minutes
                                    )

                    # ----------------------------------------
                    # 前月の予定勤務時間
                    # ----------------------------------------
                    elif current_date < date(year, month, 1):

                        pattern = self.ctx.previousMonthPatterns.get(
                            (staff_no, current_date), (0,)
                        )

                        previous_time = self._get_planned_work_time(pattern)

                        fixed_minutes += Util.convertToMinutes(previous_time)

                    # ----------------------------------------
                    # 翌月の既存シフト予定勤務時間
                    # ----------------------------------------
                    else:
                        fixed_minutes += Util.convertToMinutes(
                            self.ctx.existingDailyPlannedWorkTimes.get(
                                (staff_no, current_date), 0.0
                            )

                        )

                    current_date += timedelta(days=1)

                # ----------------------------------------
                # 週勤務時間制約
                # ----------------------------------------
                weekly_work_minutes = (
                    fixed_minutes + pulp.lpSum(planned_terms)
                )

                weekly_limit_minutes = Util.convertToMinutes(weekly_limit)

                # 2回目の計算ではslack変数を追加
                if self.mode == SolveMode.RELAXED:

                    slack = self.vars.weeklyWorkingTimeSlacks[
                        staff_no, week_start
                    ]

                    self.model += (
                        weekly_work_minutes <= weekly_limit_minutes + slack,
                        f"WeeklyWorkingTime_{staff_no}_{week_start:%Y%m%d}"
)

                else:

                    self.model += (
                        weekly_work_minutes <= weekly_limit_minutes,
                        f"WeeklyWorkingTime_{staff_no}_{week_start:%Y%m%d}"
                    )