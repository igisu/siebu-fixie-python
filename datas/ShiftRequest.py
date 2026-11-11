from dataclasses import dataclass
from dataclasses import dataclass
from datetime import datetime
from datas.Util import Util


@dataclass
class ShiftDetail:
    target_date: datetime
    requireResource: int
    requireAbilityPt: int

    def __post_init__(self):

        # 対象日
        try:
            date = datetime.strptime(self.target_date, "%Y-%m-%d")

            if date.strftime("%Y-%m-%d") != self.target_date:
                raise ValueError()

            self.target_date = date

        except ValueError:
            raise ValueError("target_dateはYYYY-MM-DD形式で指定してください")

        # 必要人数
        if not Util.is_numeric(self.requireResource):
            raise ValueError("requireResourceは整数で指定してください")
        else:
            self.requireResource = int(self.requireResource)

        # 必要能力PT
        if not Util.is_numeric(self.requireAbilityPt):
            raise ValueError("require_abilityPtは整数で指定してください")
        else:
            self.requireAbilityPt = int(self.requireAbilityPt)


@dataclass
class ShiftResource:
    abilityCd: int
    shift: list[ShiftDetail]

    def __post_init__(self):

        if type(self.abilityCd) is not int:
            raise ValueError("abilityCdは整数で指定してください")

        if not isinstance(self.shift, list):
            raise ValueError("shiftは配列で指定してください")

        for item in self.shift:
            if not isinstance(item, ShiftDetail):
                raise ValueError("shiftの要素が不正です")


@dataclass
class ShiftRequest:
    shift_ym: str
    shiftTypeCd: int
    shiftResource: list[ShiftResource]
    constraints: dict[str, bool]
    rev: int | None = None
    dateFrom: int | None = None

    def __post_init__(self):

        # シフト年月
        if not isinstance(self.shift_ym, str):
            raise ValueError("shift_ymは文字列で指定してください")

        if (
            len(self.shift_ym) != 6
            or not self.shift_ym.isascii()
            or not self.shift_ym.isdigit()
        ):
            raise ValueError("shift_ymはYYYYMM形式で指定してください")

        # シフトタイプCD
        if not Util.is_numeric(self.shiftTypeCd):
            raise ValueError("shiftTypeCdは整数で指定してください")

        # リビジョン
        if self.rev is not None:
            if not Util.is_numeric(self.rev):
                raise ValueError("revは整数またはnullで指定してください")

        # シフトリソース
        if not isinstance(self.shiftResource, list):
            raise ValueError("shiftResourceは配列で指定してください")

        for resource in self.shiftResource:
            if not isinstance(resource, ShiftResource):
                raise ValueError("shiftResourceの要素が不正です")

        # 自動生成開始日
        if self.dateFrom is not None:

            try:
                date = datetime.strptime(self.dateFrom, "%Y-%m-%d")

                if date.strftime("%Y-%m-%d") != self.dateFrom:
                    raise ValueError()
                
                self.dateFrom = date.day

            except ValueError:
                raise ValueError("dateFromはYYYY-MM-DD形式で指定してください")
        else:
            self.dateFrom = 1

        # 制約条件
        if not isinstance(self.constraints, dict):
            raise ValueError("constraintsはオブジェクトで指定してください")

        for key, value in self.constraints.items():
        
            if not isinstance(key, str):
                raise ValueError("制約名は文字列で指定してください")

            if type(value) is not bool:
                raise ValueError(f"{key}は真偽値で指定してください")

    def isEdit(self):
        return self.dateFrom is not None and self.rev is not None
    
    @staticmethod
    def normalize_null(value):
        if value is None or (
            isinstance(value, str)
            and value in ("None", "null", "")
        ):
            return None
        return value

    @property
    def year(self):
        return int(self.shift_ym[:4])

    @property
    def month(self):
        return int(self.shift_ym[4:6])

    @classmethod
    def from_dict(cls, data: dict):
        if not isinstance(data, dict):
            raise ValueError("リクエストはJSONオブジェクトで指定してください")
    
        try:
            resources = [
                ShiftResource(
                    abilityCd=int(resource["ability_cd"]),
                    shift=[
                        ShiftDetail(
                            target_date=shift["target_date"],
                            requireResource=shift["require_resource"],
                            requireAbilityPt=shift["require_ability_pt"]
                        )
                        for shift in resource["shift"]
                    ]
                )
                for resource in data["shift_resource"]
            ]
    
            return cls(
                shift_ym=data["shift_ym"],
                shiftTypeCd=int(data["shift_type_cd"]),
                shiftResource=resources,
                rev=cls.normalize_null(data.get("rev")),
                dateFrom=cls.normalize_null(data.get("from_date")),
                constraints=data.get("constraints", {})
            )
    
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError(
                f"リクエストの構造または必須項目が不正です: {e}"
            ) from e
    
    # ----------------------------------------
    # 各制約を使用するかどうかを返却
    # ----------------------------------------
    def isConstraintEnabled(self, name: str) -> bool:
        return self.constraints.get(name, True)