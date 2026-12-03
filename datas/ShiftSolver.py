import pulp
import time

from datas.SolverVariables import SolverVariables
from datas.SolverConstraints import SolverConstraints
from datas.SolverResult import SolverResult
from datas.SolverObjective import SolverObjective
from datas.Enum import SolveMode

class ShiftSolver:

    def __init__(self, context):
        self.ctx = context

    # ----------------------------------------
    # シフト最適化
    # ----------------------------------------
    def solve(self):

        resultDic = {'message':'', 'mode': None, 'result': None}

        # 1回目：通常制約
        result = self._solve_once(SolveMode.STRICT)

        if result.status == pulp.LpStatusOptimal:
            resultDic['message'] = '最適なシフトが見つかりました'
            resultDic['mode'] = SolveMode.STRICT
            resultDic['result'] = result
            
            return resultDic

        # 2回目：Slack変数を使用した再計算
        if result.status == pulp.LpStatusInfeasible:
            result = self._solve_once(SolveMode.RELAXED)

            if result.status == pulp.LpStatusOptimal:
                resultDic['message'] = '最適なシフトが見つからなかったため暫定的なシフトを表示します'
                resultDic['mode'] = SolveMode.RELAXED
                resultDic['result'] = result
                return resultDic


        resultDic['message'] = '最適なシフトが見つかりませんでした。リソースを見直してください'
        resultDic['mode'] = SolveMode.RELAXED
        resultDic['result'] = result
        return resultDic

    # ----------------------------------------
    # 1回分の最適化処理
    # ----------------------------------------
    def _solve_once(self, mode):

        start = time.perf_counter()

        # モデル生成
        model = pulp.LpProblem(
            "ShiftScheduling",
            pulp.LpMinimize
        )

        # 変数生成
        variables = SolverVariables(
            self.ctx,
            mode
        )

        # 制約生成
        constraints = SolverConstraints(
            model,
            self.ctx,
            variables,
            mode    
        )

        constraints.add_all()

        # 目的関数生成
        objective = SolverObjective(
            self.ctx,
            variables,
            mode
        )

        model += objective.build()

        # print(
        #     f"[{mode}] モデル生成時間: "
        #     f"{time.perf_counter() - start:.2f}秒",
        #     flush=True
        # )

        # print(
        #     f"変数数: {len(model.variables())}, "
        #     f"制約数: {len(model.constraints)}",
        #     flush=True
        # )

        # 最適化実行
        solve_start = time.perf_counter()

        # gapRelで局所最適解を最後まで探索せずに途中で打ち切れる(これがないとかなり処理時間がかかる)
        # CBCの既定の逐次実行を使う。threads=1もスレッド指定として渡される。
        status = model.solve(
            pulp.PULP_CBC_CMD(
                msg=True,
                timeLimit=60,
                gapRel=0.05,
            )
        )

        # print(
        #     f"[{mode}] "
        #     f"Status={pulp.LpStatus[status]}, "
        #     f"計算時間={time.perf_counter() - solve_start:.2f}秒",
        #     flush=True
        # )

        # 結果生成
        return SolverResult.from_model(
            model,
            variables,
            mode
        )