import pandas as pd
import datetime
import numpy as np

class DataframeManipulator():
    #def __init__(self, datasFromDb, abilityDataFromDb, resourceDataFromDb, holidayDataFromDb, dbDataResourceLatestRev, dbDataExclusion, dbDataResourcePresentShift = None):
        #self.dictOfAllDataframes = self.dataConversionIntoFrames(datasFromDb)
        #self.dictOfAbilityDataframes = self.eachDataConversionIntoFrame(abilityDataFromDb)
        #self.dictOfResourceDataframes = self.eachDataConversionIntoFrame(resourceDataFromDb)
        #self.dictOfHolidayDataframes = self.eachDataConversionIntoFrame(holidayDataFromDb)
        #self.dictOfResourceLatestRev = self.eachDataConversionIntoFrame(dbDataResourceLatestRev)
        #self.dictOfExclusion = self.eachDataConversionIntoFrame(dbDataExclusion)
        #if dbDataResourcePresentShift != None:
        #    self.dictOfResourcePresentShift = self.eachDataConversionIntoFrame(dbDataResourcePresentShift)
        #self.dictStaffsOnShiftTypes = {}
        
    def __init__(self, dataDicts):
        self.dataDicts = dataDicts

    """
    # データベースから取得して作成した辞書から、データフレームを作成
    """
    def eachDataConversionIntoFrame(self):
        dictOfAllDataframes = {}
        for dbKind in self.dataDicts.keys():
            oneCertainTableData = self.dataDicts[dbKind]
            containerOfOneTableData = []                                 # a temporal container for loops below
            for oneRow in oneCertainTableData:
                containerOfOneTableData.append(oneRow)

            dfOfOneTableData = pd.DataFrame(containerOfOneTableData)
            dictOfAllDataframes[dbKind] = dfOfOneTableData

        return dictOfAllDataframes



    
    # """
    # # @param dict dataFromDb: datas from database, and converted into datafranes
    # # @return dict dictOfAllDataframes
    # #                - key: name of table
    # #                - value: dataframes to manipulate datas more conveniently
    # """
    # def dataConversionIntoFrames(self, datasFromDb):
    #     dictOfAllDataframes = {}

    #     for dbKind in datasFromDb.keys():
    #         oneCertainTableData = datasFromDb[dbKind]
    #         containerOfOneTableData = []                                 # a temporal container for loops below
    #         for oneRow in oneCertainTableData:
    #             containerOfOneTableData.append(oneRow)

    #         dfOfOneTableData = pd.DataFrame(containerOfOneTableData)
    #         dictOfAllDataframes[dbKind] = dfOfOneTableData


    #     dfColumnShiftType = \
    #         ['shift_type_cd', 'shift_type_name', 'create_date', 'create_user', 'last_modify', 'last_modify_user']          # the holiday is not given on database, so should be add in the dataframe
    #     additionalHoliday = [[0, '休', datetime.datetime.now(), 'エム企画', datetime.datetime.now(), 'エム企画']]
    #     dfAdditionalHoliday = pd.DataFrame(data=additionalHoliday, columns=dfColumnShiftType)
    #     dictOfAllDataframes['m_shift_type'] = pd.concat([dfAdditionalHoliday, dictOfAllDataframes['m_shift_type']], ignore_index=True, axis=0)

    #     return dictOfAllDataframes
    

    # """
    # # For some times when want some specific rows or columns in large variety of dataframes
    # # @param dataframe dataframePreProcessed: a dataframe you wanna exert procession
    # # @param array columnSelector: accumulate some items you wanna select into the array
    # # @return dataframe selectedDataframe:
    # """
    # @staticmethod
    # def selectiveColumnExtractor(dataframePreProcessed, columnsSelector):
    #     selectedDataframe = dataframePreProcessed.loc[:, columnsSelector]

    #     return selectedDataframe

    # """
    # # 希望休のデータフレームを取ってきて、辞書に格納
    # #
    # # @return dict dictRequestedDateEachStaffs: 希望休リストを格納する
    # #       -key: スタッフNo   -value: そのスタッフの希望休リスト
    # """
    # @staticmethod
    # def requestedDateInOneYearMonth(dfStaffs, dfRequestDates, year, month):

    #     dictRequestedDateEachStaffs = {}
    #     listStaffNo = np.ravel(dfStaffs['staff_no'].to_numpy())
        
    #     # 日付をフォーマットする
    #     if len(str(month)) == 1: 
    #         month = '0' + str(month)


    #     for m in listStaffNo:
            
    #         # 各スタッフに該当する希望休データを抽出して、配列に格納
    #         listRequestedHolidayOfOneStaff = np.ravel(dfRequestDates[dfRequestDates['staff_no'] == m].loc[:, 'request_date'].to_numpy())
    #         listRequestedDayOfOneStaffOneMonth = np.empty([0])
            
    #         # 希望休配列を回す
    #         for requestedHolidaysOnestaff in range(len(listRequestedHolidayOfOneStaff)):
                
    #             # 一つの希望休の日付データを
    #             splittedDate = listRequestedHolidayOfOneStaff[requestedHolidaysOnestaff].strftime('%Y-%m-%d').split('-')
                
    #             # 一応希望休の年月が今月になっているかを確認
    #             if (splittedDate[0] == str(year)) & (splittedDate[1] == str(month)):
    #                 listRequestedDayOfOneStaffOneMonth = np.append(listRequestedDayOfOneStaffOneMonth, int(splittedDate[2]))

    #         dictRequestedDateEachStaffs[m] = listRequestedDayOfOneStaffOneMonth
        
    #     return dictRequestedDateEachStaffs
