from dataclasses import dataclass
from datas.ShiftRequest import ShiftRequest
from datetime import date

@dataclass
class SolverContext:
    shiftRequest: ShiftRequest
    year: int
    month: int
    multiFlg: int
    previousMonthLastday: int
    lastDay: int
    staffNos: list[int]
    abilityPatterns: dict[int, list[tuple]]
    assignedWorkdays: dict[tuple[int, int], bool]
    dayOfWeeks: dict[int, int]
    avoidStepStaffs: list[int]
    weeklyWorkStaffs: list[int]
    twiceWorkFlags: dict[int, bool]
    previousMonthWorkdays: dict[int, int]
    weeklyWorkdayLimits: dict[int, int]
    weeks: list[list[int]]
    fixedHolidays: dict[int, list[int]]
    dailyWorkLimits: dict[int, int]
    assignedWorkCounts: dict[int, int]
    requestedHolidays: dict[int, list[int]]
    requiredResources: dict[int, int]
    requiredAbilityPts: dict
    staffAbilityPts: dict
    previousWorkdays: dict[int, int]
    fixedWorkdays: dict[int, list[int]]
    exclusionPairs: list[tuple[int, int]]
    fixedPatterns: dict[int, list[tuple]]
    assignMethod: int
    assignTargets: dict[int, dict[int, dict[tuple, bool]]]
    previousMonthWorkDates: dict[int, set[int]]
    weeklyStandardWorkingTimes: dict[int, int]
    rangeOfWeeks: list[tuple[int, int]]
    actualWeeklyWorkTimes: dict[tuple[int, date], float]
    plannedWorkTimes: dict[tuple[int, int], float]
    previousMonthPatterns: dict[tuple[int, int], tuple]
    todayWorkExists: dict[tuple[int, str], int]
    socialInsuranceFlags: dict[int, int]
    existingDailyPlannedWorkTimes: [tuple[int, date], float] 