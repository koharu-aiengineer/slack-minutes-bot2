"""
Google Docs APIを使って議事録を新規ドキュメントとして保存する（OAuth2認証）
"""
import os
import pickle
from datetime import datetime

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive",
]

OAUTH_CREDENTIALS_FILE = os.path.join(os.path.dirname(__file__), "oauth_credentials.json")
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "token.pickle")


def _get_credentials():
    creds = None

    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(OAUTH_CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return creds


def create_google_doc(minutes: dict) -> str:
    """
    議事録dictを受け取り、Google Docsに新規ドキュメントを作成してURLを返す。

    Args:
        minutes: generate_minutes() の返り値

    Returns:
        作成したドキュメントのURL (str)
    """
    creds = _get_credentials()
    docs = build("docs", "v1", credentials=creds)
    drive = build("drive", "v3", credentials=creds)

    title = minutes.get("title", f"議事録_{datetime.now().strftime('%Y%m%d_%H%M')}")
    folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")

    # Drive APIでGoogle Docsファイルを作成
    file_metadata = {
        "name": title,
        "mimeType": "application/vnd.google-apps.document",
    }
    if folder_id:
        file_metadata["parents"] = [folder_id]

    file = drive.files().create(body=file_metadata, fields="id").execute()
    doc_id = file.get("id")

    # ドキュメント本文を構築してテキストを挿入
    body_text = _build_body(minutes)
    docs.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": [{"insertText": {"location": {"index": 1}, "text": body_text}}]},
    ).execute()

    # 「リンクを知っている全員が閲覧可能」に設定
    drive.permissions().create(
        fileId=doc_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()

    return f"https://docs.google.com/document/d/{doc_id}/edit"


def _build_body(minutes: dict) -> str:
    now = datetime.now().strftime("%Y年%m月%d日 %H:%M")
    lines = [
        f"■ {minutes['title']}",
        f"作成日時: {now}",
        "",
        "=" * 40,
        "",
    ]

    decisions = minutes.get("decisions", [])
    if decisions:
        lines.append("【決定事項】")
        lines.extend(f"  ・{d}" for d in decisions)
        lines.append("")

    todos = minutes.get("todos", [])
    if todos:
        lines.append("【ToDo】")
        lines.extend(f"  ・{t}" for t in todos)
        lines.append("")

    notes = minutes.get("notes", [])
    if notes:
        lines.append("【補足・メモ】")
        lines.extend(f"  ・{n}" for n in notes)
        lines.append("")

    return "\n".join(lines)
