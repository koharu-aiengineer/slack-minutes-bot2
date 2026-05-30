"""
OpenAI APIを使って会議メモを議事録形式に整形する
"""
import json
import os
from datetime import datetime

from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def generate_minutes(raw_text: str) -> dict:
    """
    会議メモをOpenAI APIに渡し、構造化された議事録を返す。

    Returns:
        {
            "title": str,
            "decisions": list[str],
            "todos": list[str],
            "notes": list[str],
        }
    """
    today = datetime.now().strftime("%Y年%m月%d日")

    prompt = f"""
あなたは議事録作成の専門家です。
以下の会議メモを分析し、JSON形式で議事録を作成してください。

# 会議メモ
{raw_text}

# 出力形式（必ずこのJSONのみを返してください）
{{
  "title": "会議タイトル（メモから読み取る。なければ「{today} 会議」）",
  "decisions": ["決定事項1", "決定事項2"],
  "todos": ["ToDo1（担当者や期限があれば含める）", "ToDo2"],
  "notes": ["補足・メモ1", "補足・メモ2"]
}}

# ルール
- decisionsは「〜することに決まった」「〜を行う」などの決定事項
- todosは「〜する」「〜を確認する」などのアクションアイテム
- notesは決定でもToDoでもない補足情報
- 各リストは空でもよい（その場合は空配列 [] を返す）
- JSON以外のテキストは絶対に含めないこと
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        response_format={"type": "json_object"},
    )

    result = json.loads(response.choices[0].message.content)

    # 必須キーの保証
    return {
        "title": result.get("title", f"{today} 会議"),
        "decisions": result.get("decisions", []),
        "todos": result.get("todos", []),
        "notes": result.get("notes", []),
    }
