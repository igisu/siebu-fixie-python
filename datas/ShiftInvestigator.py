import traceback
import requests
import time
import pandas as pd
import json
from dotenv import load_dotenv
from flask import Flask, jsonify
from dataclasses import asdict
from datas.DatabaseConnection import Database_connection as dbconn
from datas.DataframeManipulator import DataframeManipulator as dtmani
from datas.SolverContextBuilder import SolverContextBuilder
from datas.ShiftResponseBuilder import ShiftResponseBuilder
from datas.ShiftSolver import ShiftSolver
from setting.Settings import Settings
from datas import ShiftResponse

class ShiftInvestigator():

    def __init__(self, shiftRequest):
        self.shiftRequest = shiftRequest

    def businessLogic(self):

        try:
            # データベースからデータを取得
            db = dbconn(self.shiftRequest)
            dbDatas = db.dbConnectionActivation()
            # print(dbDatas)

            # return jsonify(self.shiftRequest.to_dict())

            # return jsonify(dbDatas)
            # return db.createShiftResourceQuery()

            # 全データをデータフレーム化して、分解
            dfAllDatas = dtmani(dbDatas).eachDataConversionIntoFrame()

            dfStaffs = dfAllDatas['m_staff']
            dfShiftTypes = dfAllDatas['m_shift_type']
            dfStaffAbilities = dfAllDatas['m_staff_ability']
            dfStaffRequestedHolidays = dfAllDatas['m_staff_request']
            dfShiftAbilities = dfAllDatas['m_shift_ability']

            dfShiftResource = dfAllDatas['t_shift_resource']
            
            dfShiftResourceLatestRev = dfAllDatas['t_shift_resource_latest_rev']
            dfHolidays = dfAllDatas['m_holiday']
            dfExclusion = dfAllDatas['m_staff_exclusion']
            dfPlannedWorktime = dfAllDatas['t_shift_resource_planned_worktime']      

            # return jsonify(dfPlannedWorktime.to_dict())
            # 編集モードの場合には、現在のシフトのデータを取得する
            shiftResourcePresentShift = None
            if (self.shiftRequest.isEdit()):
                shiftResourcePresentShift = dfAllDatas['t_shift_resource_present_shift']


            # 必要なマスタ情報が存在していない場合、そのまま返る
            if (dfStaffs.empty
                or dfShiftTypes.empty
                or dfStaffAbilities.empty
                or dfShiftAbilities.empty):
                return jsonify({
                    "header": {
                        "result": True,
                        "message": "必要なデータが不足しています。"
                    },
                    "body": {
                        "response": {
                            "is_optimal": False,
                            "calculated_shift_permutation": []
                        }
                    }
                })

            attendanceData = {}
            # スタッフの実働データを取得
            if Settings.attendanceIntegrationFlg:
                attendanceData = self.loadAttendanceData(
                    dfStaffs,
                    self.shiftRequest.shift_ym
                )

            # return jsonify(dfStaffs.to_dict())

            # Context生成
            context = SolverContextBuilder(
                self.shiftRequest,
                dfStaffs,
                dfShiftTypes,
                dfStaffAbilities,
                dfStaffRequestedHolidays,
                dfShiftAbilities,
                dfShiftResource,
                dfShiftResourceLatestRev,
                dfHolidays,
                dfExclusion,
                dfPlannedWorktime,
                attendanceData,
                shiftResourcePresentShift
            ).build()

            # return jsonify({
            #     str(key): value
            #     for key, value in context.assignedWorkCounts.items()
            # })

            # 最適化
            solver = ShiftSolver(context)

            result = solver.solve()

            # レスポンス生成
            response = ShiftResponseBuilder(context).build(
                result['result'],
                result['mode'],
                communication_result=True,
                message=result['message']
            )

            # print(response)

            return jsonify(response)

        except Exception as e:
            # print(e)
            return jsonify({
                "header": {
                    "result": False,
                    "message": traceback.format_exc()
                },
                "body": {
                    "response": {
                        "is_optimal": False,
                        "calculated_shift_permutation": []
                    }
                }
            }), 500


    """
    # 勤怠APIからのデータ取得
    """
    def loadAttendanceData(self, dfStaffs, shiftYm):

        staffs = []

        for row in dfStaffs.itertuples():

            if pd.isna(row.attendance_staff_no):
                continue

            if str(row.attendance_staff_no).strip() == "":
                continue

            staffs.append({
                "shift_staff_no": int(row.staff_no),
                "shift_staff_name": str(row.staff_name),
                "attendance_staff_no": str(row.attendance_staff_no),
                "weekly_standard_working_time": (
                    float(row.weekly_standard_working_time)
                    if pd.notna(row.weekly_standard_working_time)
                    else None
                )
            })

        # print(json.dumps({
        #     "base_ym": self.shiftRequest.shift_ym,
        #     "month_range": 1,
        #     "months_before": 0,
        #     "staffs": staffs
        # }, indent=4))

        response = requests.post(
            Settings.attendanceApiUrl,
            headers={
                "X-Fixie-Token": Settings.fixieToken,
                "Accept": "application/json",
            },
            json={
                "base_ym": self.shiftRequest.shift_ym,
                "month_range": 1,
                "months_before": 0,
                "staffs": staffs
            },
            timeout=(3, 10)
        )

        req = response.request


        response.raise_for_status()

        data = response.json()


        if not data.get("header", {}).get("result"):
            raise ValueError(
                data.get("header", {}).get("message", "勤怠APIエラー")
            )

        return data["body"]