from enum import Enum

"""
# 1回目の計算を厳格に、2回目の計算では緩和条件を加えて行う
"""
class SolveMode(Enum):
    STRICT = "strict"
    RELAXED = "relaxed"

"""
# 制約条件の種類
"""
class Constraints(Enum):
    WEEKLY_WORKING_TIME = "weekly_working_time"
    CONSECUTIVE_WORK_LIMIT = "consecutive_work_limit"
    FIXED_HOLIDAY = "fixed_holiday"
    REQUESTED_HOLIDAY = "requested_holiday"
    EXCLUSION = "exclusion"
    DAILY_WORK_LIMIT = "daily_work_limit"
    WEEKLY_WORKDAY = "weekly_workday"
    REQUIRE_RESOURCE = "require_resource"