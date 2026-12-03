from datetime import datetime, date, timedelta
import math
import calendar

class Util:

    @staticmethod
    def is_numeric(value):
        """数値判定"""
        try:
            float(value)
            return True
        except (ValueError, TypeError):
            return False

    @staticmethod
    def get_first_day(shift_ym):
        """対象年月の初日を取得"""
        year = int(str(shift_ym)[:4])
        month = int(str(shift_ym)[4:6])

        return date(year, month, 1)

    @staticmethod
    def get_last_day(shift_ym):
        """対象年月の最終日を取得"""
        year = int(str(shift_ym)[:4])
        month = int(str(shift_ym)[4:6])

        last_day = calendar.monthrange(year, month)[1]

        return date(year, month, last_day)

    @staticmethod
    def get_previous_ym(shift_ym):
        """対象年月の前月ymを取得"""
        first_date = Util.get_first_day(shift_ym)
        pre_first_date = first_date - timedelta(days=1)

        return pre_first_date.strftime("%Y%m")

    @staticmethod
    def convertToMinutes(timeValue, min = 10):
        """時間（独自記法）から分（int）へ変換する"""

        # 整数部分（時間）を取得
        hours = int(timeValue)    
        
        # 小数部分を取得し、浮動小数点の誤差を防ぐために round() を使用
        decimalPart = round(timeValue - hours, 2)   
        
        # 小数第1位の数値を取り出し、min を掛けて「分」を算出
        # 例: 6.1 の場合、 0.1 * 10 = 1 → 1 * 10 = 10分
        minutes = round(decimalPart * 10) * min 
        
        # 総分数を計算
        totalMinutes = (hours * 60) + minutes   
        
        return int(totalMinutes)    

    @staticmethod
    def uConvertToTimeFloat(minutes, min = 10):
        """分（int）から時間（独自記法）へ変換する"""   

        # 時間と余りの分に分解
        hours = math.floor(minutes / 60)
        minutes = minutes % 60  
        
        # 分を「小数第1位の数値」に変換（例: 10分なら 1）
        decimalPart = (minutes / min) / 10  
        
        # 時間と小数部分を合算
        return hours + decimalPart   
    
    @staticmethod
    def time_addition(value1, value2, minMinutes = 10):
        """少数表記の時間の加算を行う"""
        v1 = Util.convertToMinutes(value1, minMinutes)
        v2 = Util.convertToMinutes(value2, minMinutes)  
        
        totalMinutes = v1 + v2  
        return Util.uConvertToTimeFloat(totalMinutes, minMinutes)       