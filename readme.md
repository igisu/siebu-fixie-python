# 本番デプロイ方法

基本的にこのファイル内の情報は、開発環境には必要ありません。

# IIS サーバのインストール

サーバパネルから、いつも通り。
いつもの ASP 関連に加え、「CGI」にチェック入れとけば OK なはず。

# python 環境の作成

下記から python 本体をダウンロードする

    https://www.python.org/downloads/

インストールは下記の QIITA の記事で

    https://qiita.com/Obataskill/items/4cfe0d4d8cec8a140b8e

インストールが終わったら下記のコマンドで path が通っていることを確認

    python -V

※バージョンが表示されれば OK

## Python 仮想環境構築

python のプロジェクトフォルダ（C:\inetpub\wwwpython\app.seibu.work）で下記のコマンドを実行

    python -m venv venv

続けて下記のコマンドで activate する（仮想環境内へ入る）

    .\venv\Scripts\activate

## IIS から python を実行させるための準備

IISのhttpplatformhandlerとpythonのwaitressを利用する

まずは、httpplatformhandler をインストール

    https://www.iis.net/downloads/microsoft/httpplatformhandler

仮想環境内で flask と waitress をインストールする

    pip install flask waitress

## IISでサイトをバインドする

- サイトを作成する
- app.pyとwaitress_server.pyとweb.configをプロジェクトルートフォルダに配置する
- pythonログフォルダにIIS_IUSRSへフルアクセス権限を与える
- バインドしたURLで、ブラウザから確認する

## 初期画面が表示されたら、pythonに必要なパッケージをインストールする

必要なパッケージはrequirements.txtに記載されているが、下記が必要。

    pip install flask
    pip install flask_cors
    pip install pulp
    pip install pandas
    pip install datetime
    pip install numpy
    pip install pymysql
    pip install waitress

※numpyはpandasの依存ライブラリのため自動で入るはず
※requirements.txtからインストールしてもいいはず

# 関連リンク

IIS・PHP

    https://nerino.seesaa.net/article/php8_install.html

＋ MYSQL 関連

    https://qiita.com/heimaru1231/items/6940e4472606cc49aa09

IIS 版 mod rewrite

    https://learn.microsoft.com/ja-jp/iis/extensions/url-rewrite-module/using-the-url-rewrite-module

    https://iis-umbraco.azurewebsites.net/downloads/microsoft/url-rewrite

python インストール

    https://qiita.com/Obataskill/items/4cfe0d4d8cec8a140b8e


httpplatformhandlerダウンロード

    https://www.iis.net/downloads/microsoft/httpplatformhandler
