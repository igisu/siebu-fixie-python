from flask import Flask, request, abort
from flask_cors import CORS
from datas.ShiftInvestigator import ShiftInvestigator
from datas.ShiftRequest import ShiftRequest
import traceback

app = Flask(__name__)
CORS(app)                                                                                  # permit accesses from all origins
# 下位アドレスとして/hogeのみを許可し、各アドレスの5000番ポートのみを許可する方法は下記の通り。
# cors = CORS(app, resources={r'/hoge/*': {'origins': ['https://zenn.dev:5000', 'https://google.com']}})

@app.route("/optimalShiftInvestigator", methods = ["POST"])
def responseWithDataPermutations():
    try:
        data = request.get_json()
        shiftRequest = ShiftRequest.from_dict(data)
        response = ShiftInvestigator(
            shiftRequest
        ).businessLogic()

        return response
    
    except Exception as e:
        return "error:\n" + traceback.format_exc()

        # app.logger.exception("シフト生成APIでエラーが発生しました")

        # return {
        #     "header": {
        #         "result": False,
        #         "message": "シフト生成処理でエラーが発生しました"
        #     }
        # }, 500


@app.errorhandler(404) # 404エラーが発生した場合の処理
def error_404(error):
    message = '404エラー'

    return message

# 実行
if __name__ == '__main__':
    app.debug = True
    app.run(debug=True, port=5000)