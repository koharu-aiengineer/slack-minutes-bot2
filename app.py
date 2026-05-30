"""
Slack議事録自動生成Bot - メインアプリ
"""
import threading
import requests
import os
from dotenv import load_dotenv

load_dotenv()  # 必ず最初に呼ぶ

from flask import Flask, request, jsonify
from slack_handler import verify_slack_signature
from openai_handler import generate_minutes
from gdocs_handler import create_google_doc

app = Flask(__name__)


@app.route("/slack/events", methods=["POST"])
def slack_events():
    """Slack Events API のURL検証チャレンジに応答する"""
    data = request.json
    if data and data.get("type") == "url_verification":
        return jsonify({"challenge": data["challenge"]})
    return jsonify({"status": "ok"})


@app.route("/slack/meeting", methods=["POST"])
def slack_meeting():
    """
    /meeting スラッシュコマンドを受け取り、議事録を生成してGoogle Docsに保存する。
    Slackの3秒タイムアウトを避けるため、処理はバックグラウンドスレッドで行う。
    """
    if not verify_slack_signature(request):
        return jsonify({"error": "Invalid signature"}), 403

    text = request.form.get("text", "").strip()
    response_url = request.form.get("response_url")
    user_name = request.form.get("user_name", "Unknown")

    if not text:
        return jsonify({
            "response_type": "ephemeral",
            "text": (
                "会議内容を入力してください。\n\n"
                "*使い方:*\n"
                "```\n"
                "/meeting 今日の会議\n"
                "・A社に見積送付\n"
                "・来週打ち合わせ\n"
                "・広告改善検討\n"
                "```"
            ),
        })

    # バックグラウンドで処理（Slackの3秒タイムアウト対策）
    thread = threading.Thread(
        target=_process_meeting,
        args=(text, response_url, user_name),
        daemon=True,
    )
    thread.start()

    return jsonify({
        "response_type": "ephemeral",
        "text": "⏳ 議事録を生成中です... しばらくお待ちください",
    })


def _process_meeting(text: str, response_url: str, user_name: str):
    """バックグラウンドで議事録を生成し、結果をSlackに送信する"""
    try:
        minutes = generate_minutes(text)
        doc_url = create_google_doc(minutes)

        message = (
            f"✅ *議事録を作成しました！* （{user_name} さんのリクエスト）\n"
            f"📄 <{doc_url}|Google Docsで開く>\n\n"
            f"*タイトル:* {minutes['title']}\n\n"
            f"*決定事項:*\n" + "\n".join(f"　・{d}" for d in minutes["decisions"]) + "\n\n"
            f"*ToDo:*\n" + "\n".join(f"　・{t}" for t in minutes["todos"])
        )
        payload = {"response_type": "in_channel", "text": message}

    except Exception as e:
        payload = {
            "response_type": "ephemeral",
            "text": f"❌ エラーが発生しました: {str(e)}",
        }

    requests.post(response_url, json=payload, timeout=10)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(debug=True, port=port)
