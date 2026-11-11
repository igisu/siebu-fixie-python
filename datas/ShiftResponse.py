
from dataclasses import dataclass, field, asdict


# 勤務情報組合せ
@dataclass
class CalculatedShiftPermutation:
    staff_no: int
    target_date: str
    ability_cd: int
    workday_flg: bool


# シフト調査結果
@dataclass
class ShiftResult:
    calculated_shift_permutation: list[CalculatedShiftPermutation] = field(
        default_factory=list
    )
    is_optimal: bool = False


# レスポンスボディ
@dataclass
class ResponseBody:
    response: ShiftResult = field(default_factory=ShiftResult)


# レスポンスヘッダ
@dataclass
class ResponseHeader:
    result: bool = False
    message: str = ""


# レスポンス全体
@dataclass
class ShiftResponse:
    header: ResponseHeader = field(default_factory=ResponseHeader)
    body: ResponseBody = field(default_factory=ResponseBody)

    def to_dict(self):
        return asdict(self)
