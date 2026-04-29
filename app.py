from flask import Flask, render_template, request, flash
from dotenv import load_dotenv
from linebot import LineBotApi
from linebot.models import TextSendMessage
import os
import requests

# .env 読み込み
load_dotenv()

app = Flask(__name__)
app.secret_key = "your-secret-key"

# LINE 用
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
LINE_USER_ID = os.getenv("LINE_USER_ID")
line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)

# Zoom 用（固定トークンではなく、毎回生成する）
ZOOM_ACCOUNT_ID = os.getenv("ZOOM_ACCOUNT_ID")
ZOOM_CLIENT_ID = os.getenv("ZOOM_CLIENT_ID")
ZOOM_CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")
ZOOM_USER_ID = os.getenv("ZOOM_USER_ID")  # メールアドレス or "me"


# ============================
# Zoom アクセストークン生成（必須）
# ============================
def get_zoom_access_token():
    url = "https://zoom.us/oauth/token"
    params = {
        "grant_type": "account_credentials",
        "account_id": ZOOM_ACCOUNT_ID
    }
    auth = (ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET)

    response = requests.post(url, params=params, auth=auth)

    if response.status_code == 200:
        return response.json().get("access_token")
    else:
        print("Zoom Token Error:", response.text)
        return None


# ============================
# Zoom 会議作成
# ============================
def create_zoom_meeting():
    access_token = get_zoom_access_token()
    if not access_token:
        print("Zoom アクセストークン取得失敗")
        return None

    url = f"https://api.zoom.us/v2/users/{ZOOM_USER_ID}/meetings"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "topic": "自動作成ミーティング（Flask＋Zoom＋LINE）",
        "type": 1,  # インスタントミーティング
        "settings": {
            "join_before_host": True
        }
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 201:
        data = response.json()
        return data.get("join_url")
    else:
        print("Zoom API エラー:", response.status_code, response.text)
        return None


# ============================
# Flask ルーティング
# ============================
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Zoom 会議作成
        join_url = create_zoom_meeting()

        if not join_url:
            flash("Zoom 会議の作成に失敗しました。", "error")
            return render_template("index.html")

        # LINE に送信
        try:
            message_text = f"Zoom 会議を作成しました。\n参加リンクはこちらです：\n{join_url}"
            line_bot_api.push_message(
                LINE_USER_ID,
                TextSendMessage(text=message_text)
            )
            flash("Zoom 会議を作成し、LINE にリンクを送信しました！", "success")

        except Exception as e:
            flash(f"LINE 送信中にエラーが発生しました: {str(e)}", "error")

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
