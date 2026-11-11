from dataclasses import dataclass, field
import pulp
from datas.Enum import SolveMode

@dataclass
class SolverResult:

    """
    変数
        - status: 最適化の結果
        - mode: 最適化のモード
        - assignments: シフトの組み合わせ key: (staff_no, day), value: (ability_pattern, ...)
    SolverResult(
        status=1,
        mode=SolveMode.STRICT,
        assignments={
            (1, 1): (1,),
            (1, 2): (0,),
            (1, 3): (1, 2),
            (2, 1): (2,)
        }
    )
    """
    status: int
    mode: SolveMode
    assignments: dict = field(default_factory=dict)

    @classmethod
    def from_model(cls, model, variables, mode):

        assignments = {}

        if model.status == pulp.LpStatusOptimal:

            for (staff_no, day, pattern), var in variables.x.items():

                if pulp.value(var) is not None and pulp.value(var) > 0.5:

                    assignments[(staff_no, day)] = pattern

        return cls(
            status=model.status,
            mode=mode,
            assignments=assignments
        )