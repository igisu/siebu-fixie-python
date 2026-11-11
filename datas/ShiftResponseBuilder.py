import datetime
import pulp
from datas.Enum import SolveMode

class ShiftResponseBuilder:

    def __init__(self, context):
        self.ctx = context

    # ----------------------------------------
    # APIレスポンス生成
    # ----------------------------------------
    def build(self, result, mode, communication_result=True, message=""):

        request = self.ctx.shiftRequest

        permutations = []

        for staff_no, patterns in self.ctx.abilityPatterns.items():

            # スタッフが保有する能力一覧
            abilities = sorted({
                ability
                for pattern in patterns
                for ability in pattern
                if ability != 0
            })

            for day in range(1, self.ctx.lastDay + 1):

                # 最適化で選択された勤務パターン
                assigned_pattern = result.assignments.get(
                    (staff_no, day),
                    (0,)
                )

                for ability_cd in abilities:

                    permutations.append({
                        "staff_no": int(staff_no),
                        "target_date": datetime.date(
                            self.ctx.year,
                            self.ctx.month,
                            day
                        ).strftime("%Y-%m-%d"),
                        "ability_cd": int(ability_cd),
                        "workday_flg": ability_cd in assigned_pattern
                    })

        return {
            "header": {
                "result": communication_result,
                "message": message
            },
            "body": {
                "response": {
                    "is_optimal": (
                        result.status == pulp.LpStatusOptimal and mode == SolveMode.STRICT
                    ),
                    "calculated_shift_permutation": permutations
                }
            }
        }