import pymysql

from setting.Settings import Settings
from datas.ShiftRequest import ShiftRequest
from datas.Util import Util
from datetime import datetime, date, timedelta
import calendar

class Database_connection():

    # @param shiftRequest: シフトリクエスト
    def __init__(self, shiftRequest: ShiftRequest):
        self.shiftRequest = shiftRequest         

    # データベースに関するメタ情報を返却
    # def metaDbConnection(self):
    #     return pymysql.connect(
    #         host= Settings.dbhost,
    #         port = int(3306),
    #         db = Settings.db,
    #         user = Settings.user,
    #         passwd = Settings.passwd,
    #         charset = 'utf8',
    #     )

    def metaDbConnection(self):
        return pymysql.connect(
            host=Settings.dbhost,
            port=Settings.dbport,
            db=Settings.db,
            user=Settings.user,
            passwd=Settings.passwd,
            charset='utf8mb4',
        )
    
    """
    # マスタ系にアクセスするためにクエリを生成するメソッド
    #
    # @return dict dictsqlArticle: マスタ系テーブルに関する全クエリを格納
    #       -key : テーブル名  
    #       -value: クエリ文
    """
    def sqlQueriesArticulation(self):

        # 画面から来た能力を正とする
        # shiftResourceからability_cdを取得（重複除去）
        abilityCds = sorted({
            int(resource.abilityCd)
            for resource in self.shiftRequest.shiftResource
        })

        # IN句用の文字列を生成
        abilityCdStr = ",".join(map(str, abilityCds)) or "NULL"

        queries = {
            "m_staff": self.createStaffQuery(abilityCdStr),
            "m_shift_type": self.createShiftTypeQuery(),
            "m_staff_request": self.createStaffRequestQuery(abilityCdStr),
            "m_shift_ability": self.createShiftAbilityQuery(abilityCdStr),
            "m_staff_ability": self.createStaffAbilityQuery(abilityCdStr),
            "t_shift_resource": self.createShiftResourceQuery(),
            "t_shift_resource_latest_rev": self.createShiftResourceLatestRevQuery(abilityCdStr),
            "m_holiday": self.createHolidayQuery(),
            "m_staff_exclusion": self.createStaffExclusionQuery(abilityCdStr),
            "t_shift_resource_planned_worktime": self.createPlannedWorktimeQuery(abilityCdStr)
        }

        # 編集モードの場合には、
        if (self.shiftRequest.isEdit()):
            queries["t_shift_resource_present_shift"] = self.createShiftResourcePresentShiftQuery()

        return queries

    """
    # スタッフマスタ
    """
    def createStaffQuery(self, abilityCdStr):

        # スタッフは画面側から来た能力を正とする
        # shiftResourceからability_cdを取得（重複除去）
        # abilityCds = sorted({
        #     int(resource.abilityCd)
        #     for resource in self.shiftRequest.shiftResource
        # })

        # # IN句用の文字列を生成
        # abilityCdStr = ",".join(map(str, abilityCds))

        oneQueryArticle = "SELECT "
        oneQueryArticle += "    MS.staff_no, "
        oneQueryArticle += "    MS.staff_name, "
        oneQueryArticle += "    MS.week_workday, "
        oneQueryArticle += "    MS.week_holiday, "
        oneQueryArticle += "    MS.avoid_stepstone_flg, "
        oneQueryArticle += "    MS.twice_work_flg, "
        oneQueryArticle += "    MS.disabled_flg, "
        oneQueryArticle += "    MS.attendance_staff_no, "
        oneQueryArticle += "    MS.weekly_standard_working_time "
        oneQueryArticle += "FROM m_staff AS MS "
        oneQueryArticle += "WHERE MS.disabled_flg = 0 "
        oneQueryArticle += "AND EXISTS ( "
        oneQueryArticle += "    SELECT 1 "
        oneQueryArticle += "    FROM m_staff_ability AS MSA "
        oneQueryArticle += "    WHERE MSA.staff_no = MS.staff_no "
        oneQueryArticle += "    AND MSA.shift_type_cd = ({}) ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "    AND MSA.ability_cd IN ({}) ".format(abilityCdStr)
        oneQueryArticle += ") "
        oneQueryArticle += "ORDER BY MS.staff_no ASC "

        return oneQueryArticle

    """
    # シフトタイプマスタ
    """
    def createShiftTypeQuery(self):
        oneQueryArticle = ''
        # FIXME 休みの方のmulti_flgとassign_methodを書き直す 
        oneQueryArticle += " SELECT "
        oneQueryArticle += "     shift_type_cd, "
        oneQueryArticle += "     shift_type_name, "
        oneQueryArticle += "     multi_flg, "
        oneQueryArticle += "     assign_method, "
        oneQueryArticle += "     planned_working_time "
        oneQueryArticle += " FROM "
        oneQueryArticle += "     m_shift_type "
        oneQueryArticle += " WHERE "
        oneQueryArticle += "     shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd)

        return oneQueryArticle

    """
    # シフト能力マスタ
    """
    def createShiftAbilityQuery(self, abilityCdStr):

        oneQueryArticle = ''
        
        oneQueryArticle = "SELECT "
        oneQueryArticle += "    shift_type_cd, "
        oneQueryArticle += "    ability_cd, "
        oneQueryArticle += "    planned_working_time "
        oneQueryArticle += "FROM "
        oneQueryArticle += "    m_shift_ability "
        oneQueryArticle += "WHERE "
        oneQueryArticle += "    shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "    AND ability_cd IN ({}) ".format(abilityCdStr)
        oneQueryArticle += "ORDER BY "
        oneQueryArticle += "    ability_cd "

        return oneQueryArticle

    """
    # スタッフ希望休マスタ
    """
    def createStaffRequestQuery(self, abilityCdStr):
        oneQueryArticle = ''
        
        # 日付のフォーマット
        # if len(str(month)) == 1: 
        #     month = '0' + str(month)
        #     requestYm = str(year) + str(month)
        # elif len(str(month)) == 2:
        #     requestYm = str(year) + str(month)

        oneQueryArticle = " SELECT "
        oneQueryArticle += "    MSR.staff_no, "
        oneQueryArticle += "    MSR.request_date "
        oneQueryArticle += " FROM "
        oneQueryArticle += "    m_staff_request AS MSR "
        oneQueryArticle += " WHERE "
        oneQueryArticle += "    DATE_FORMAT(request_date, '%Y%m') = {}".format(self.shiftRequest.shift_ym)
        oneQueryArticle += "    AND staff_no IN ( "
        oneQueryArticle += "        SELECT "
        oneQueryArticle += "            DISTINCT m_staff.staff_no "
        oneQueryArticle += "        FROM "
        oneQueryArticle += "            m_staff "
        oneQueryArticle += "            INNER JOIN( "
        oneQueryArticle += "                SELECT "
        oneQueryArticle += "                    staff_no "
        oneQueryArticle += "                FROM "
        oneQueryArticle += "                    m_staff_ability "
        oneQueryArticle += "                WHERE "
        oneQueryArticle += "                    shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "                    AND ability_cd IN ({}) ".format(abilityCdStr)
        oneQueryArticle += "            ) AS MSA ON MSA.staff_no = m_staff.staff_no "
        oneQueryArticle += "        WHERE "
        oneQueryArticle += "            disabled_flg = 0"
        oneQueryArticle += "    ) "

        return oneQueryArticle

    """
    # スタッフ能力マスタ
    """
    def createStaffAbilityQuery(self, abilityCdStr):

        # # 画面から来た能力を正とする
        # # shiftResourceからability_cdを取得（重複除去）
        # abilityCds = sorted({
        #     int(resource.abilityCd)
        #     for resource in self.shiftRequest.shiftResource
        # })

        # # IN句用の文字列を生成
        # abilityCdStr = ",".join(map(str, abilityCds))

        oneQueryArticle = ''
        oneQueryArticle = "SELECT "
        oneQueryArticle += "    staff_no, "
        oneQueryArticle += "    shift_type_cd, "
        oneQueryArticle += "    ability_cd, "
        oneQueryArticle += "    priority, "
        oneQueryArticle += "    ability_pt, "
        oneQueryArticle += "    assign_rate, "
        oneQueryArticle += "    min_assign_count "
        oneQueryArticle += "FROM "
        oneQueryArticle += "    m_staff_ability "
        oneQueryArticle += "WHERE "
        oneQueryArticle += "    staff_no IN ( "
        oneQueryArticle += "        SELECT staff_no FROM m_staff WHERE disabled_flg = 0 "
        oneQueryArticle += "    )"
        oneQueryArticle += "    AND shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "    AND ability_cd IN ({}) ".format(abilityCdStr)
        oneQueryArticle += "ORDER BY "
        oneQueryArticle += "    staff_no, "
        oneQueryArticle += "    shift_type_cd, "
        oneQueryArticle += "    ability_cd "  

        return oneQueryArticle

    """
    # 過去シフトリソーストランザクション
    """
    def createShiftResourceQuery(self):
        # 過去シフトの中から、今月1日の6日前からのデータを取得
        oneQueryArticle = ''

        # 今月1日
        first_date = datetime.strptime(
            self.shiftRequest.shift_ym + "01",
            "%Y%m%d"
        )

        # 今月1日の6日前
        start_date = (first_date - timedelta(days=6)).strftime('%Y-%m-%d')

        # 前月の年月
        previous_ym = Util.get_previous_ym(
            self.shiftRequest.shift_ym
        )

        oneQueryArticle = "SELECT "
        oneQueryArticle += "    allData.shift_ym, "
        oneQueryArticle += "    allData.rev, "
        oneQueryArticle += "    allData.shift_type_cd, "
        oneQueryArticle += "    allData.target_date, "
        oneQueryArticle += "    allData.staff_no, "
        oneQueryArticle += "    allData.ability_cd "
        oneQueryArticle += "FROM "
        oneQueryArticle += "    t_shift_resource AS allData "
        oneQueryArticle += "    INNER JOIN ( "
        oneQueryArticle += "        SELECT "
        oneQueryArticle += "            shift_ym, "
        oneQueryArticle += "            shift_type_cd, "
        oneQueryArticle += "            rev "
        oneQueryArticle += "        FROM "
        oneQueryArticle += "            t_shift "
        oneQueryArticle += "        WHERE "
        oneQueryArticle += "            open_flg = 1 "
        oneQueryArticle += "            AND shift_ym = {} ".format(previous_ym)
        oneQueryArticle += "        GROUP BY "
        oneQueryArticle += "            shift_ym, shift_type_cd, rev "
        oneQueryArticle += "    ) AS ex "
        oneQueryArticle += "        ON allData.shift_type_cd = ex.shift_type_cd "
        oneQueryArticle += "        AND allData.rev = ex.rev "
        oneQueryArticle += "        AND allData.shift_ym = ex.shift_ym "
        oneQueryArticle += "WHERE "
        oneQueryArticle += "    allData.target_date >= {} ".format(start_date)
        return oneQueryArticle


    """
    # t_shift_resourceの最新リビジョンを取得する
    """
    def createShiftResourceLatestRevQuery(self, abilityCdStr):
        thisYM = ''

        # if len(str(month)) == 1: 
        #     month = '0' + str(month)
        #     thisYM = str(year) + str(month)
        # elif len(str(month)) == 2:
        #     thisYM = str(year) + str(month)

        oneQueryArticle = ''   
        oneQueryArticle += " SELECT "
        oneQueryArticle += "     staff_no, "
        oneQueryArticle += "     DATE_FORMAT(TSR.target_date, '%d') AS target_date, "
        oneQueryArticle += "     COUNT(*) AS cnt "
        oneQueryArticle += " FROM "
        oneQueryArticle += "     t_shift_resource AS TSR "
        oneQueryArticle += "     INNER JOIN ( "
        oneQueryArticle += "         SELECT "
        oneQueryArticle += "             shift_ym, "
        oneQueryArticle += "             shift_type_cd, "
        oneQueryArticle += "             rev "
        oneQueryArticle += "         FROM "
        oneQueryArticle += "             t_shift "
        oneQueryArticle += "         WHERE "
        oneQueryArticle += "             shift_ym = {} ".format(self.shiftRequest.shift_ym)
        oneQueryArticle += "             AND shift_type_cd != {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "             AND open_flg = 1 "
        oneQueryArticle += "         GROUP BY "
        oneQueryArticle += "             shift_ym, "
        oneQueryArticle += "             shift_type_cd, "
        oneQueryArticle += "             rev "
        oneQueryArticle += "         UNION "

        oneQueryArticle += "         SELECT "
        oneQueryArticle += "             shift_ym, "
        oneQueryArticle += "             shift_type_cd, "
        oneQueryArticle += "             MAX(rev) AS rev "
        oneQueryArticle += "         FROM "
        oneQueryArticle += "             t_shift "
        oneQueryArticle += "         WHERE "
        oneQueryArticle += "             shift_ym = {} ".format(self.shiftRequest.shift_ym)
        oneQueryArticle += "             AND shift_type_cd != {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "         GROUP BY "
        oneQueryArticle += "             shift_ym, "
        oneQueryArticle += "             shift_type_cd "
        oneQueryArticle += "         HAVING "
        oneQueryArticle += "             MAX(open_flg) = 0 "
        oneQueryArticle += "     ) AS SUB ON TSR.shift_ym = SUB.shift_ym "
        oneQueryArticle += "     AND TSR.shift_type_cd = SUB.shift_type_cd "
        oneQueryArticle += "     AND TSR.rev = SUB.rev "

        oneQueryArticle += " GROUP BY "
        oneQueryArticle += "     staff_no, "
        oneQueryArticle += "     TSR.target_date "

        # スタッフCDを画面上に存在するものに絞る
        oneQueryArticle += "     HAVING "
        oneQueryArticle += "        staff_no IN ( "
        oneQueryArticle += "            SELECT DISTINCT staff_no FROM m_staff_ability "
        oneQueryArticle += "            WHERE shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd) 
        oneQueryArticle += "            AND ability_cd IN ({}) ".format(abilityCdStr) 
        oneQueryArticle += "        ) "

        oneQueryArticle += " ORDER BY "
        oneQueryArticle += "     staff_no ASC, "
        oneQueryArticle += "     TSR.target_date ASC"

        return oneQueryArticle


    """
    # 編集画面において使う、現シフトの情報をリソースから取ってくる
    """
    def createShiftResourcePresentShiftQuery(self):
        thisYM = ''

        oneQueryArticle = ''    
        
        # あるシフトタイプ、現年月、対象リビジョンにあたるデータ(編集画面で実際に出しているデータ)を抽出
        oneQueryArticle =  "SELECT "
        oneQueryArticle += "    allData.shift_ym, "
        oneQueryArticle += "    allData.rev, "
        oneQueryArticle += "    allData.shift_type_cd, "
        oneQueryArticle += "    DATE_FORMAT(allData.target_date, '%d') AS target_date, "
        oneQueryArticle += "    allData.staff_no, "
        oneQueryArticle += "    allData.ability_cd, "
        oneQueryArticle += "    allData.ability_pt "
        oneQueryArticle += "FROM "
        oneQueryArticle += "    t_shift_resource AS allData "
        oneQueryArticle += "    JOIN ( "
        oneQueryArticle += "        SELECT "
        oneQueryArticle += "            shift_type_cd, "
        oneQueryArticle += "            shift_ym, "
        oneQueryArticle += "            rev AS j_rev "
        oneQueryArticle += "        FROM "
        oneQueryArticle += "            t_shift_resource "
        oneQueryArticle += "        WHERE "
        oneQueryArticle += "            shift_type_cd = {}".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "            AND shift_ym = {} ".format(self.shiftRequest.shift_ym)
        oneQueryArticle += "            AND rev = {} ".format(self.shiftRequest.rev)
        oneQueryArticle += "        GROUP BY "
        oneQueryArticle += "            shift_type_cd "
        oneQueryArticle += "    ) AS ex ON allData.shift_type_cd = ex.shift_type_cd "
        oneQueryArticle += "    AND allData.shift_ym = ex.shift_ym "
        oneQueryArticle += "    AND allData.rev = ex.j_rev "

        return oneQueryArticle

    """
    # 祝日データを取得するクエリを取得
    """
    def createHolidayQuery(self):

        # if len(str(month)) == 1: 
        #     monthStandardized = '0' + str(month)
        #     shiftYm = str(year) + '-' + str(monthStandardized) + '-' + '%'
        # elif len(str(month)) == 2:
        #     shiftYm = str(year) + '-' + str(month) + '-' + '%'
        
        oneQueryArticle = ''   
        oneQueryArticle = "SELECT "
        oneQueryArticle += "    holiday, "
        oneQueryArticle += "    holiday_name "
        oneQueryArticle += "FROM "
        oneQueryArticle += "    m_holiday "
        oneQueryArticle += "WHERE "
        oneQueryArticle += "    holiday >= '{}'".format(Util.get_first_day(self.shiftRequest.shift_ym).strftime('%Y-%m-%d'))
        oneQueryArticle += "    AND holiday <= '{}'".format(Util.get_last_day(self.shiftRequest.shift_ym).strftime('%Y-%m-%d'))

        return oneQueryArticle

    """
    # スタッフ相性設定テーブルからデータを抽出する。
    """
    def createStaffExclusionQuery(self, abilityCdStr):
        # # 画面から来た能力を正とする
        # # shiftResourceからability_cdを取得（重複除去）
        # abilityCds = sorted({
        #     int(resource.abilityCd)
        #     for resource in self.shiftRequest.shiftResource
        # })

        # # IN句用の文字列を生成
        # abilityCdStr = ",".join(map(str, abilityCds))

        oneQueryArticle = ''
        
        oneQueryArticle =  "SELECT "
        oneQueryArticle += "    staff_no_a, "
        oneQueryArticle += "    staff_no_b "
        oneQueryArticle += "FROM  "
        oneQueryArticle += "    m_staff_exclusion AS base "
        oneQueryArticle += "WHERE "
        oneQueryArticle += "    base.staff_no_a IN ( "
        oneQueryArticle += "        SELECT "
        oneQueryArticle += "            staff_no "    
        oneQueryArticle += "        FROM "
        oneQueryArticle += "            m_staff_ability "
        oneQueryArticle += "        WHERE "
        oneQueryArticle += "            shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "            AND ability_cd IN ({}) ".format(abilityCdStr)
        oneQueryArticle += "    ) "
        oneQueryArticle += "    AND "
        oneQueryArticle += "    base.staff_no_b IN ( "              
        oneQueryArticle += "        SELECT "
        oneQueryArticle += "            staff_no "
        oneQueryArticle += "        FROM "
        oneQueryArticle += "            m_staff_ability "
        oneQueryArticle += "        WHERE "
        oneQueryArticle += "            shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += "            AND ability_cd IN ({}) ".format(abilityCdStr)
        oneQueryArticle += "    ) "
            

        return oneQueryArticle


    def createPlannedWorktimeQuery(self, abilityCdStr):

        oneQueryArticle = ''
        oneQueryArticle += " SELECT "
        oneQueryArticle += " 	BASE.staff_no, "
        oneQueryArticle += " 	DATE_FORMAT(BASE.target_date, '%d') AS target_date, "
        oneQueryArticle += "    ( "
        oneQueryArticle += "        SUM( "
        oneQueryArticle += "            FLOOR(COALESCE(PLANNED.planned_working_time, 0)) * 60 "
        oneQueryArticle += "            + "
        oneQueryArticle += "            ROUND( "
        oneQueryArticle += "                (COALESCE(PLANNED.planned_working_time, 0) "
        oneQueryArticle += "                 - FLOOR(COALESCE(PLANNED.planned_working_time, 0))) * 100 "
        oneQueryArticle += "            ) "
        oneQueryArticle += "        ) DIV 60 "
        oneQueryArticle += "        + "
        oneQueryArticle += "        MOD( "
        oneQueryArticle += "            SUM( "
        oneQueryArticle += "                FLOOR(COALESCE(PLANNED.planned_working_time, 0)) * 60 "
        oneQueryArticle += "                + "
        oneQueryArticle += "                ROUND( "
        oneQueryArticle += "                    (COALESCE(PLANNED.planned_working_time, 0) "
        oneQueryArticle += "                     - FLOOR(COALESCE(PLANNED.planned_working_time, 0))) * 100 "
        oneQueryArticle += "                ) "
        oneQueryArticle += "            ), 60 "
        oneQueryArticle += "        ) / 100 "
        oneQueryArticle += "    ) AS planned_work_time "
        oneQueryArticle += " FROM "
        oneQueryArticle += " 	( "
        oneQueryArticle += "         SELECT TSR.* "
        oneQueryArticle += "         FROM t_shift_resource AS TSR "
        oneQueryArticle += " 		INNER JOIN ( "
        oneQueryArticle += " 			 "
        oneQueryArticle += " 			SELECT "
        oneQueryArticle += " 				shift_ym, "
        oneQueryArticle += " 				shift_type_cd, "
        oneQueryArticle += " 				rev "
        oneQueryArticle += " 			FROM "
        oneQueryArticle += " 				t_shift "
        oneQueryArticle += " 			WHERE "
        oneQueryArticle += " 				shift_ym = {}".format(self.shiftRequest.shift_ym) 
        oneQueryArticle += " 				AND shift_type_cd != {}".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += " 				AND open_flg = 1 "
        oneQueryArticle += " 			GROUP BY "
        oneQueryArticle += " 				shift_ym, "
        oneQueryArticle += " 				shift_type_cd, "
        oneQueryArticle += " 				rev "
        oneQueryArticle += " 			UNION "
        oneQueryArticle += " 			SELECT "
        oneQueryArticle += " 				shift_ym, "
        oneQueryArticle += " 				shift_type_cd, "
        oneQueryArticle += " 				MAX(rev) AS rev "
        oneQueryArticle += " 			FROM "
        oneQueryArticle += " 				t_shift "
        oneQueryArticle += " 			WHERE "
        oneQueryArticle += " 				shift_ym = {}".format(self.shiftRequest.shift_ym)
        oneQueryArticle += " 				AND shift_type_cd != {}".format(self.shiftRequest.shiftTypeCd)
        oneQueryArticle += " 				AND disabled_flg = 0 " 
        oneQueryArticle += " 			GROUP BY "
        oneQueryArticle += " 				shift_ym, "
        oneQueryArticle += " 				shift_type_cd "
        oneQueryArticle += " 			HAVING "
        oneQueryArticle += " 				MAX(open_flg) = 0 "
        oneQueryArticle += " 		) AS SUB ON TSR.shift_ym = SUB.shift_ym "
        oneQueryArticle += " 		AND TSR.shift_type_cd = SUB.shift_type_cd "
        oneQueryArticle += " 		AND TSR.rev = SUB.rev "
        oneQueryArticle += " 	) AS BASE "
        oneQueryArticle += " 	LEFT JOIN ( "
        oneQueryArticle += " 		SELECT "
        oneQueryArticle += " 			MST.shift_type_cd, "
        oneQueryArticle += " 			MSA.ability_cd, "
        oneQueryArticle += " 			ROUND( "
        oneQueryArticle += " 				COALESCE( "
        oneQueryArticle += " 					CASE "
        oneQueryArticle += " 						 "
        oneQueryArticle += " 						WHEN MSA.planned_working_time IS NULL THEN MST.planned_working_time "
        oneQueryArticle += " 						ELSE MSA.planned_working_time "
        oneQueryArticle += " 					END, "
        oneQueryArticle += " 					0 "
        oneQueryArticle += " 				), 1 "
        oneQueryArticle += " 			) AS planned_working_time "
        oneQueryArticle += " 		FROM "
        oneQueryArticle += " 			m_shift_type AS MST "
        oneQueryArticle += " 			LEFT JOIN m_shift_ability AS MSA ON MSA.shift_type_cd = MST.shift_type_cd "
        oneQueryArticle += " 	) AS PLANNED ON PLANNED.shift_type_cd = BASE.shift_type_cd "
        oneQueryArticle += " 	AND PLANNED.ability_cd = BASE.ability_cd "
        oneQueryArticle += " GROUP BY "
        oneQueryArticle += " 	BASE.staff_no, "
        oneQueryArticle += " 	BASE.target_date "

        # スタッフCDを画面上に存在するものに絞る
        oneQueryArticle += "     HAVING "
        oneQueryArticle += "        BASE.staff_no IN ( "
        oneQueryArticle += "            SELECT DISTINCT staff_no FROM m_staff_ability "
        oneQueryArticle += "            WHERE shift_type_cd = {} ".format(self.shiftRequest.shiftTypeCd) 
        oneQueryArticle += "            AND ability_cd IN ({}) ".format(abilityCdStr) 
        oneQueryArticle += "        ) "

        oneQueryArticle += " ORDER BY "
        oneQueryArticle += "     BASE.staff_no ASC, "
        oneQueryArticle += "     BASE.target_date ASC"

        return oneQueryArticle

    """
    # 実際にデータベースにアクセスしてクエリを実行し、データを取ってくる
    """
    def dbConnectionActivation(self):

        dictDbDatas = {}
        conn = self.metaDbConnection()

        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:

                for dbKind, query in self.sqlQueriesArticulation().items():

                    cursor.execute(query)
                    dictDbDatas[dbKind] = cursor.fetchall()

        finally:
            conn.close()

        return dictDbDatas
