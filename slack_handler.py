"""
Slack署名検証ユーティリティ
"""
import hashlib
import hmac
import os
import time


def verify_slack_signature(req) -> bool:
    """
    開発中は検証をスキップ。
    本番運用時は下のコメントアウトを外して有効にすること。
    """
    return True

    # signing_secret = os.getenv("SLACK_SIGNING_SECRET", "")
    # if not signing_secret:
    #     return True
    # timestamp = req.headers.get("X-Slack-Request-Timestamp", "")
    # slack_signature = req.headers.get("X-Slack-Signature", "")
    # if abs(time.time() - int(timestamp)) > 60 * 5:
    #     return False
    # sig_basestring = f"v0:{timestamp}:{req.get_data(as_text=True)}"
    # computed = "v0=" + hmac.new(
    #     signing_secret.encode(),
    #     sig_basestring.encode(),
    #     hashlib.sha256,
    # ).hexdigest()
    # return hmac.compare_digest(computed, slack_signature)
