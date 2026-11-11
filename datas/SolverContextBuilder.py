from ast import pattern
from datetime import timedelta, date, datetime
from flask import jsonify
import calendar
from itertools import combinations
from datas.SolverContext import SolverContext
import pandas as pd
from datas.Util import Util
from flask import Response


class SolverContextBuilder:

    def __init__(
        self,
        shiftRequest,
        dfStaffs,
        shiftTypes,
        staffAbilities,
        staffRequestedHolidays,
        shiftAbilities,
        shiftResource,
        shiftResourceLatestRev,
        holidays,
        exclusion,
        plannedWorktime,
        attendanceData,
        shiftResourcePresentShift = None
    ):
        self.shiftRequest = shiftRequest
        self.dfStaffs = dfStaffs
        self.dfShiftTypes = shiftTypes
        self.dfStaffAbilities = staffAbilities
        self.dfStaffRequestedHolidays = staffRequestedHolidays
        self.dfShiftAbilities = shiftAbilities
        self.dfShiftResource = shiftResource
        self.dfShiftResourceLatestRev = shiftResourceLatestRev
        self.dfHolidays = holidays
        self.dfExclusion = exclusion
        self.dfPlannedWorktime = plannedWorktime
        self.attendanceData = attendanceData or []
        self.dfShiftResourcePresentShift = shiftResourcePresentShift

    def build(self):
        # 基本情報
        shift_ym = int(self.shiftRequest.shift_ym)
        shift_type_cd = int(self.shiftRequest.shiftTypeCd)

        # 何日から編集するかをself.shiftRequestから取得
        # 日付フォーマットから%dだけを抜き出してint化
        dateFrom = self.shiftRequest.dateFrom
                
        # 年月
        year = shift_ym // 100
        month = shift_ym % 100

        # 月末日
        lastDay = calendar.monthrange(year, month)[1]

        multiFlg = self._get_multi_flg()

        previousMonthLastday = self.get_previous_month_lastday()

        # スタッフ情報
        staffNos = self._build_staff_nos()

        # スタッフごとの能力パターン
        abilityPatterns = self._build_patterns_by_staff(staffNos, multiFlg)

        # (1, 3)で、スタッフＮo1のスタッフが、3日に、ほかのシフトタイプで勤務していることを表す
        assignedWorkdays = self._build_assigned_workdays()

        # 各日付の曜日の対応辞書(日曜=0 月曜=1)
        dayOfWeeks = self._build_day_of_weeks()

        # 飛び石回避するスタッフを取得
        # staffNOのリスト
        avoidStepStaffs = self._build_avoid_stepstone_staffs()

        # 休曜日がはまっていないスタッフを取得
        # 週勤務日数が決まっているスタッフ
        weeklyWorkStaffs = self._build_weekly_work_staffs()        

        # dict[staff_no] = 0 or 1で判定
        twiceWorkFlags = self._build_twice_work_flags()

        #  前月の最終週のスタッフごとの勤務日数
        #{
        #    1: 3,
        #    2: 5
        #}
        previousMonthWorkdays = self._build_previous_month_workdays()

        # 週勤務日数上限
        # dict[staffNo]= Limit
        weeklyWorkdayLimits = self._buildWeeklyWorkdayLimits()
        
        # 対象月に含まれる週ごとの日付リスト
        weeks = self._build_weeks(year, month)

        # スタッフごとの固定休を返す辞書
        fixedHolidays = self._build_fixed_holidays()

        # スタッフごとの1日の勤務上限回数を返す辞書(1回または2回)
        dailyWorkLimits = self._build_daily_work_limits()

        # (staffNo, date)でほかのシフトタイプですでに勤務割り当て済み回数を返す辞書
        assignedWorkCounts = self._build_assigned_work_counts()

        # スタッフごとの希望休
        requestedHolidays = self._build_requested_holidays(year, month)

        # 必要リソースの辞書
        # (abilityCd, day) = 必要人数
        requiredResources = self._build_required_resources()

        # 必要能力ポイントの辞書
        # (abilityCd, day) = 必要能力ポイント
        requiredAbilityPts = self._build_required_ability_pts()

        # スタッフごとの能力ポイントの辞書
        # (staffNo, abilityCd) = 能力ポイント
        staffAbilityPts = self._build_staff_ability_pts()

        # 前月の勤務日を取得
        previousWorkdays = self._build_previous_workdays()

        # 現在の勤務日から5日前までのデータ
        fixedWorkdays = self._build_fixed_workdays()

        # 同日勤務禁止スタッフの組み合わせ
        exclusionPairs = self._build_exclusion_pairs()

        # 編集開始日前の確定勤務パターン
        fixedPatterns = self._build_fixed_patterns()

        assignMethod = self._get_assign_method()

        # 割り当て目標回数
        assignTargets = self._build_assign_targets(assignMethod)

        # 前月の勤務日  set(staffno, day)
        previousMonthWorkDates = self._build_previous_month_work_dates()

        # 勤怠連携の場合
        # 週基準勤務時間(dict[staff_no] = 週基準勤務時間)
        weeklyStandardWorkingTimes = self._build_weekly_standard_working_times()

        # 範囲内の週(list[(start_week, end_week)])
        rangeOfWeeks = self._build_range_of_weeks(year, month)

        # 実働時間(staff_no, day) = 実働時間
        actualWeeklyWorkTimes = self._build_actual_weekly_work_times()

        # 予定勤務時間を取得(shift_type_cd, ability_cd) = 予定勤務時間    
        plannedWorkTimes = self._build_planned_work_times()

        # 前月の勤務パターンを取得
        previousMonthPatterns = self._build_previous_month_patterns()

        todayWorkExists = self._build_today_work_exists()

        socialInsuranceFlags = self._build_social_insurance_flags()

        existingDailyPlannedWorkTimes = self._build_existing_daily_planned_work_times(year, month)

        return SolverContext(
            shiftRequest = self.shiftRequest,
            year = year,
            month = month,
            multiFlg=multiFlg,
            previousMonthLastday=previousMonthLastday,
            lastDay=lastDay,
            staffNos=staffNos,
            abilityPatterns = abilityPatterns,
            assignedWorkdays = assignedWorkdays,
            dayOfWeeks = dayOfWeeks,
            avoidStepStaffs = avoidStepStaffs,
            weeklyWorkStaffs = weeklyWorkStaffs,
            twiceWorkFlags = twiceWorkFlags,
            previousMonthWorkdays = previousMonthWorkdays,
            weeklyWorkdayLimits = weeklyWorkdayLimits,
            weeks = weeks,
            fixedHolidays = fixedHolidays,
            dailyWorkLimits = dailyWorkLimits,
            assignedWorkCounts = assignedWorkCounts,
            requestedHolidays = requestedHolidays,
            requiredResources = requiredResources,
            requiredAbilityPts = requiredAbilityPts,
            staffAbilityPts = staffAbilityPts,
            previousWorkdays = previousWorkdays,
            fixedWorkdays = fixedWorkdays,
            exclusionPairs = exclusionPairs,
            fixedPatterns = fixedPatterns,
            assignMethod = assignMethod,
            assignTargets = assignTargets,
            previousMonthWorkDates = previousMonthWorkDates,
            weeklyStandardWorkingTimes = weeklyStandardWorkingTimes,
            rangeOfWeeks = rangeOfWeeks,
            actualWeeklyWorkTimes = actualWeeklyWorkTimes,
            plannedWorkTimes = plannedWorkTimes,
            previousMonthPatterns = previousMonthPatterns,
            todayWorkExists = todayWorkExists,
            socialInsuranceFlags = socialInsuranceFlags,
            existingDailyPlannedWorkTimes = existingDailyPlannedWorkTimes,
        )

    # ----------------------------------------
    # シフトタイプのマルチFLG
    # ----------------------------------------
    def _get_multi_flg(self):

        rows = self.dfShiftTypes.loc[
            self.dfShiftTypes["shift_type_cd"] == self.shiftRequest.shiftTypeCd,
            "multi_flg"
        ]

        if rows.empty:
            raise ValueError(
                f"シフトタイプが見つかりません: {self.shiftRequest.shiftTypeCd}"
            )

        return int(rows.iloc[0])

    # ----------------------------------------
    # 前月の最終日
    # ----------------------------------------
    def get_previous_month_lastday(self):

        previous_ym = Util.get_previous_ym(self.shiftRequest.shift_ym)
        previous_year = int(previous_ym) // 100
        previous_month = int(previous_ym) % 100

        previous_month_last_day = calendar.monthrange(
            previous_year,
            previous_month
        )[1]
        # print(previous_ym)

        return previous_month_last_day

    # ----------------------------------------
    # 対象スタッフ一覧
    # ----------------------------------------
    def _build_staff_nos(self):

        return (
            self.dfStaffs["staff_no"]
            .drop_duplicates()
            .astype(int)
            .tolist()
        )

    # ----------------------------------------
    # スタッフ別の勤務可能パターン
    # ----------------------------------------
    def _build_patterns_by_staff(
        self,
        staffNos,
        isMultiMode
    ):

        df = self.dfStaffAbilities

        # スタッフ別の保有能力
        # スタッフNO    能力
        #     1         [1, 2, 3]
        #     2         [1, 2, 3]
        grouped = (
            df.groupby("staff_no")["ability_cd"]
            .apply(lambda s: sorted(set(map(int, s))))
            .to_dict()
        )

        patterns_by_staff = {}

        for staff_no in staffNos:

            abilities = grouped.get(staff_no, [])

            # 休み + 単独勤務
            # [(0,),(1,),(2,)]のような単独能力
            patterns = [(0,)]
            patterns.extend((a,) for a in abilities)

            # マルチモードの場合は兼務パターンを追加
            # [ (1, 2),(1, 3),(2, 3)]のような組み合わせ能力
            if isMultiMode:
                patterns.extend(combinations(abilities, 2))

            patterns_by_staff[staff_no] = patterns

        return patterns_by_staff


    # ----------------------------------------
    # 他シフトタイプの登録済み勤務日
    # ----------------------------------------
    def _build_assigned_workdays(self):

        df = self.dfShiftResourceLatestRev

        if df.empty:
            return set()

        return set(
            zip(
                df.loc[df["cnt"] > 0, "staff_no"].astype(int),
                df.loc[df["cnt"] > 0, "target_date"].astype(int)
            )
        )

    # ----------------------------------------
    # 飛び石を回避するスタッフを取得
    # ----------------------------------------
    def _build_avoid_stepstone_staffs(self):
        avoid_step_staffs = self.dfStaffs.loc[
            self.dfStaffs["avoid_stepstone_flg"] == 1,
            "staff_no"
        ].tolist()
        
        return avoid_step_staffs

    # ----------------------------------------
    # 休曜日がはまってないスタッフを取得
    # ----------------------------------------
    def _build_weekly_work_staffs(self):

        df = self.dfStaffs

        return df.loc[
            df["week_holiday"].isna(),
            "staff_no"
        ].tolist()

    # ----------------------------------------
    # 二回勤務スタッフを取得するための辞書(dict[staff_no] = 0 or 1で判定)
    # ----------------------------------------
    def _build_twice_work_flags(self):

        return self.dfStaffs.set_index("staff_no")[
            "twice_work_flg"
        ].to_dict()

    # ----------------------------------------
    # 前月の最終週の勤務
    # ----------------------------------------
    def _build_previous_month_workdays(self):

        df = self.dfShiftResource

        if df is None or df.empty:
            return {}

        return (
            df.drop_duplicates(["staff_no", "target_date"])
            .groupby("staff_no")
            .size()
            .to_dict()
        )

    # ----------------------------------------
    # 前月の最終週の勤務
    # ----------------------------------------
    def _build_previous_month_work_dates(self):

        df = self.dfShiftResource

        if df is None or df.empty:
            return {}

        df = df.copy()

        # YYYY-MM-DD → 日番号
        df["target_date"] = pd.to_datetime(
            df["target_date"],
            format="%Y-%m-%d"
        ).dt.day

        return (
            df.drop_duplicates(["staff_no", "target_date"])
            .groupby("staff_no")["target_date"]
            .apply(lambda s: set(s.astype(int)))
            .to_dict()
        )

    # ----------------------------------------
    # 週勤務日数上限
    # ----------------------------------------
    def _buildWeeklyWorkdayLimits(self):

        df = self.dfStaffs

        targets = df[df["week_holiday"].isna()]

        return {
        int(row.staff_no): (
            7 if pd.isna(row.week_workday)
            else int(row.week_workday)
        )
        for row in targets.itertuples()
    }

    # ----------------------------------------
    # 対象月に含まれる週番号のリスト
    # ----------------------------------------
    def _build_weeks(self, year, month):

        days_in_month = calendar.monthrange(year, month)[1]

        weeks = []
        week = []

        for day in range(1, days_in_month + 1):

            current_date = date(year, month, day)

            # 月曜日から新しい週を開始
            if current_date.weekday() == 0 and week:
                weeks.append(week)
                week = []

            week.append(day)

        # 最後の週を追加
        if week:
            weeks.append(week)

        return weeks

    # ----------------------------------------
    # 固定休日の構築
    # 1: {0, 6},
    # 2: {2},
    # 3: {1, 4}
    # ----------------------------------------
    def _build_fixed_holidays(self):

        fixed_holidays = {}

        for row in self.dfStaffs.itertuples():

            if pd.isna(row.week_holiday):
                continue

            holidays = set()

            for value in str(row.week_holiday).split(","):

                value = value.strip()

                if not value.isdigit():
                    continue

                day_of_week = int(value)

                if 0 <= day_of_week <= 6:
                    holidays.add(day_of_week)

            if holidays:
                fixed_holidays[int(row.staff_no)] = holidays

        return fixed_holidays

    # ----------------------------------------
    # 1日あたりの最大勤務回数
    # twice_work_flg = 1ならば2を返す。それ以外は1を返す
    # ----------------------------------------
    def _build_daily_work_limits(self):

        return {
            int(row.staff_no): (
                2 if row.twice_work_flg == 1 else 1
            )
            for row in self.dfStaffs.itertuples()
        }

    # ----------------------------------------
    # 他シフトタイプの登録済み勤務回数
    # (staffNo, day) = cnt
    # ----------------------------------------
    def _build_assigned_work_counts(self):

        df = self.dfShiftResourceLatestRev

        if df.empty:
            return {}

        return {
            (int(row.staff_no), int(row.target_date)): int(row.cnt)
            for row in df.itertuples()
        }

    # ----------------------------------------
    # 各日付の曜日の対応辞書(日曜=0 月曜=1)
    # ----------------------------------------
    def _build_day_of_weeks(self):

        year = self.shiftRequest.year
        month = self.shiftRequest.month

        last_day = calendar.monthrange(year, month)[1]

        return {
            day: (date(year, month, day).weekday() + 1) % 7
            for day in range(1, last_day + 1)
        }

    # ----------------------------------------
    # スタッフの希望休
    # ----------------------------------------
    def _build_requested_holidays(self, year, month):

        df = self.dfStaffRequestedHolidays.copy()

        # データが存在しない場合
        if df is None or df.empty:
            return {}

        # 日付型に変換
        df["request_date"] = pd.to_datetime(df["request_date"])

        # 対象年月で絞り込み
        df = df[
            (df["request_date"].dt.year == year) &
            (df["request_date"].dt.month == month)
        ]

        # スタッフごとに希望休の日をまとめる
        grouped = (
            df.groupby("staff_no")["request_date"]
            .apply(lambda dates: set(dates.dt.day))
            .to_dict()
        )

        return {
            int(staff_no): days
            for staff_no, days in grouped.items()
        }

    # ----------------------------------------
    # 必要リソースの構築
    # ----------------------------------------
    def _build_required_resources(self):

        required_resources = {}

        for resource in self.shiftRequest.shiftResource:

            ability_cd = resource.abilityCd

            for shift in resource.shift:

                day = shift.target_date.day

                required_resources[ability_cd, day] = shift.requireResource

        return required_resources

    # ----------------------------------------
    # 必要能力ptの構築
    # ----------------------------------------
    def _build_required_ability_pts(self):

        return {
            (int(resource.abilityCd), shift.target_date.day):
                float(shift.requireAbilityPt)

            for resource in self.shiftRequest.shiftResource
            for shift in resource.shift
        }

    # ----------------------------------------
    # スタッフごとの能力pt
    # ----------------------------------------
    def _build_staff_ability_pts(self):

        df = self.dfStaffAbilities

        if df is None or df.empty:
            return {}

        return {
            (int(row.staff_no), int(row.ability_cd)): float(row.ability_pt)
            for row in df.itertuples()
        }

    # ----------------------------------------
    # 過去の勤務データ(staff_no, target_date):勤務回数
    # ----------------------------------------
    def _build_previous_workdays(self):

        df = self.dfShiftResource

        if df.empty:
            return set()

        return {
            (int(row.staff_no), pd.Timestamp(row.target_date).date())
            for row in df.itertuples()
        }

    # ----------------------------------------
    # 編集モードにおける、現在の勤務データから5日前までのデータ(staff_no, target_date)
    # ----------------------------------------
    def _build_fixed_workdays(self):

        if not self.shiftRequest.isEdit:
            return set()

        date_from = self.shiftRequest.dateFrom

        df = self.dfShiftResourcePresentShift

        # データがなければからのセットを返却
        if (df is None or df.empty):
            return set()

        df = df[df["target_date"].astype(int) < date_from]

        return {
            (int(row.staff_no), int(row.target_date))
            for row in df.itertuples()
        }

    # ----------------------------------------
    # 同日勤務禁止スタッフの組み合わせ
    # ----------------------------------------
    def _build_exclusion_pairs(self):

        df = self.dfExclusion

        if df.empty:
            return []

        return list({
            tuple(sorted((
                int(row.staff_no_a),
                int(row.staff_no_b)
            )))
            for row in df.itertuples()
            if row.staff_no_a != row.staff_no_b
        })

    # ----------------------------------------
    # 編集開始日前の確定勤務パターン
    # {
    #     (1, 1): (1,),
    #     (1, 2): (1, 2),
    #     (1, 3): (2,),
    #     (2, 1): (1,)
    # } 
    # ----------------------------------------
    def _build_fixed_patterns(self):

        date_from = self.shiftRequest.dateFrom

        if date_from <= 1:
            return {}

        #Noneでなければコピー、Noneなら空のDataFrameを作成
        df = self.dfShiftResourcePresentShift.copy() if self.dfShiftResourcePresentShift is not None else pd.DataFrame()

        # データがなければからのセットを返却
        if (df is None or df.empty):
            return {}

        # 編集開始日より前のみ取得
        df["target_date"] = df["target_date"].astype(int)

        df = df[df["target_date"] < date_from]

        # スタッフ・日付ごとに能力をまとめる
        grouped = (
            df.groupby(["staff_no", "target_date"])["ability_cd"]
            .apply(lambda s: tuple(sorted(set(map(int, s)))))
            .to_dict()
        )

        return grouped

    # ----------------------------------------
    # 割り当て比率取得
    # ----------------------------------------
    def _get_assign_method(self):

        rows = self.dfShiftTypes.loc[
            self.dfShiftTypes["shift_type_cd"] == self.shiftRequest.shiftTypeCd,
            "assign_method"
        ]

        return int(rows.iloc[0])
    
    # ----------------------------------------
    # 割り当て方法によって、比率、優先順のどちらを使うか
    # ----------------------------------------
    def _build_assign_targets(self, assign_method):

        if assign_method == 0:
            return self._build_priority_assign_targets()

        elif assign_method == 1:
            return self._build_rate_assign_targets()

        raise ValueError(
            f"Unsupported assign_method: {assign_method}"
        )

    # ----------------------------------------
    # 割り当て目標回数
    # (スタッフNO, 能力CD) -> (目標回数, 固定回数指定の有無)
    # ----------------------------------------
    def _build_rate_assign_targets(self):

        df = self.dfStaffAbilities

        # (スタッフNO, 能力CD) -> (目標回数, 固定回数指定の有無)
        targets = {}

        for resource in self.shiftRequest.shiftResource:

            ability_cd = resource.abilityCd

            # 能力ごとの月間必要人数
            required = sum(
                detail.requireResource
                for detail in resource.shift
            )

            rows = df[df["ability_cd"] == ability_cd]

            # 最小勤務回数を使うスタッフ
            fixed_rows = rows[
                rows["min_assign_count"].fillna(0) > 0
            ]

            # 比率で決めるスタッフ
            rate_rows = rows[
                rows["min_assign_count"].fillna(0) <= 0
            ]

            # 固定回数指定スタッフ
            fixed_total = 0

            # target[staff, ability] = (min_assign_count, FLG)
            for row in fixed_rows.itertuples():

                count = int(row.min_assign_count)

                targets[(int(row.staff_no), int(ability_cd))] = (
                    count, True
                )

                fixed_total += count

            # 比率割り当て対象の残り人数
            remaining = max(0, required - fixed_total)

            if rate_rows.empty:
                continue

            # 比率を用いた目標回数の計算
            rate_total = rate_rows["assign_rate"].fillna(0).sum()

            if rate_total <= 0:
                continue

            allocations = []

            for row in rate_rows.itertuples():

                rate = float(row.assign_rate or 0)

                raw_count = remaining * float(rate) / float(rate_total)

                allocations.append([
                    int(row.staff_no),
                    int(raw_count),
                    raw_count - int(raw_count)
                ])

            # 小数部分の大きいスタッフから余りを配分
            remainder = remaining - sum(
                item[1] for item in allocations
            )

            allocations.sort(key=lambda item: -item[2])

            # raw_count - int(raw_count)は1未満であるため、人数を回せば必ず割り振れる
            for item in allocations[:remainder]:
                item[1] += 1

            for staff_no, count, _ in allocations:
                targets[(staff_no, int(ability_cd))] = (
                    count, False
                )

        return targets

    # ----------------------------------------
    # 優先度の構築
    # (スタッフNO, 能力CD) -> 勤務回数目標
    # ----------------------------------------
    def _build_priority_assign_targets(self):

        df = self.dfStaffAbilities

        if df is None or df.empty:
            return {}

        # スタッフマスタからスタッフNoを抽出
        staff_nos = set(
            self.dfStaffs["staff_no"].astype(int)
        )

        df = df[
            df["staff_no"].isin(staff_nos)
        ].copy()

        # 能力ごとの必要人数合計
        required_resources = self._build_required_resources()

        required_totals = {}

        # 能力ごとの必要人数を集計
        for (ability_cd, day), count in required_resources.items():

            # 編集モードでは編集対象日以降のみ
            if day < self.shiftRequest.dateFrom:
                continue

            required_totals[ability_cd] = (
                required_totals.get(ability_cd, 0) + int(count)
            )

        targets = {}

        # 能力単位で目標回数を配分
        for ability_cd, group in df.groupby("ability_cd"):

            ability_cd = int(ability_cd)

            required_count = required_totals.get(ability_cd, 0)

            if required_count <= 0:
                continue

            # priorityは1以上を想定
            group = group[group["priority"] > 0].copy()

            if group.empty:
                continue

            # 優先順位の逆数を重みとする
            # 優先順が大きいほど重みが小さくなり勤務回数の割り当ては小さくなる
            group["weight"] = 1.0 / group["priority"].astype(float)

            total_weight = group["weight"].sum()

            for row in group.itertuples():

                staff_no = int(row.staff_no)

                target = (
                    required_count
                    * float(row.weight)
                    / total_weight
                )

                targets[(staff_no, ability_cd)] = (
                    float(target),
                    False
                )

        return targets

    # ----------------------------------------
    # 週基準勤務時間を取得するための辞書(dict[staff_no] = 週基準勤務時間)
    # ----------------------------------------
    def _build_weekly_standard_working_times(self):

        return self.dfStaffs.set_index("staff_no")[
            "weekly_standard_working_time"
        ].to_dict()

    # ----------------------------------------
    # 週のリストの作成(週開始日, 週終了日)
    # ----------------------------------------
    def _build_range_of_weeks(self, year, month):

        first_day = date(year, month, 1)
        last_day = date(
            year,
            month,
            calendar.monthrange(year, month)[1]
        )

        # 対象月の1日を含む週の月曜日
        monday = first_day - timedelta(days=first_day.weekday())

        weeks = []

        while monday <= last_day:

            sunday = monday + timedelta(days=6)

            weeks.append((monday, sunday))

            monday += timedelta(days=7)

        return weeks

    # ----------------------------------------
    # 実働時間を集計 (staff_no, week_start_day(%Y-%m-%d)) = 実働時間
    # ----------------------------------------    
    def _build_actual_weekly_work_times(self):

        result = {}

        for staff in self.attendanceData:

            staff_no = int(staff["shift_staff_no"])

            for month in staff.get("monthly_work_times", []):

                for week in month.get("weekly_work_times", []):

                    week_start = date.fromisoformat(
                        week["week_start_date"]
                    )

                    key = (staff_no, week_start)

                    result[key] = (
                        result.get(key, 0.0)
                        + float(week["worktime"])
                    )

        return result

    # ----------------------------------------
    # 予定勤務時間を取得
    # ----------------------------------------
    def _build_planned_work_times(self):

        # シフトタイプごとの予定勤務時間
        shift_type_times = {
            int(row.shift_type_cd): float(row.planned_working_time)
            for row in self.dfShiftTypes.itertuples()
            if pd.notna(row.planned_working_time)
        }

        # 能力ごとの予定勤務時間
        planned_work_times = {}

        for row in self.dfShiftAbilities.itertuples():

            shift_type_cd = int(row.shift_type_cd)
            ability_cd = int(row.ability_cd)

            if pd.notna(row.planned_working_time):
                work_time = float(row.planned_working_time)
            else:
                work_time = shift_type_times.get(shift_type_cd, 0.0)

            planned_work_times[(shift_type_cd, ability_cd)] = work_time

        return planned_work_times

    # ----------------------------------------
    # 既存シフトで取得された予定勤務時間を取得
    # ----------------------------------------
    def _build_existing_daily_planned_work_times(self, year, month):

        result = {}

        df = self.dfPlannedWorktime

        if df is None or df.empty:
            return result

        for row in df.itertuples(index=False):

            staff_no = int(row.staff_no)

            target_date = date(
                year,
                month,
                int(row.target_date)
            )

            work_time = (
                0.0
                if pd.isna(row.planned_work_time)
                else float(row.planned_work_time)
            )

            result[(staff_no, target_date)] = work_time

        return result

    # ----------------------------------------
    # 前月の勤務パターンを作成
    # ----------------------------------------
    def _build_previous_month_patterns(self):

        df = self.dfShiftResource

        if df is None or df.empty:
            return {}

        df = df.copy()

        # 日付をdate型に変換
        df["target_date"] = pd.to_datetime(
            df["target_date"]
        ).dt.date

        # スタッフ・日付ごとに能力をまとめる
        grouped = (
            df.groupby(["staff_no", "target_date"])["ability_cd"]
            .apply(lambda s: tuple(sorted(set(map(int, s)))))
            .to_dict()
        )

        return {
            (int(staff_no), target_date): pattern
            for (staff_no, target_date), pattern in grouped.items()
        }

    # ----------------------------------------
    # 今日の実績勤怠があるかのフラグ(staff_no, ym) = 0 or 1
    # ----------------------------------------
    def _build_today_work_exists(self):

        result = {}

        for staff in self.attendanceData:

            staff_no = int(staff["shift_staff_no"])

            for month in staff.get("monthly_work_times", []):

                key = (staff_no, str(month["ym"]))

                result[key] = int(
                    month.get("today_work_exist", 0)
                )

        return result

    # ----------------------------------------
    # 社保加入FLG ((staff_no) = 0 or 1)
    # ----------------------------------------
    def _build_social_insurance_flags(self):

        result = {}

        for staff in self.attendanceData:

            staff_no = int(staff["shift_staff_no"])

            result[staff_no] = int(
                staff.get("social_insurance_flg", 0)
            )

        return result