from waitress import serve
import app

# HttpPlatformHandler でプロセスが起動する時に、待受ポート値が
# HTTP_PLATFORM_PORT という環境変数で与えられるので、
# この値を利用して waitress を起動する。
import os
PORT=os.environ.get("HTTP_PLATFORM_PORT")

# Web.config 側でポートを起動パラメータに指定して、args からとる方法でも OK
# import sys
# PORT=sys.argv[1]

serve(app.app, host='127.0.0.1', port=PORT)