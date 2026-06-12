import base64
import hashlib
import hmac
import json
import os
import urllib.request


LINE_REPLY_API = "https://api.line.me/v2/bot/message/reply"


def _json_response(status_code, payload):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def _get_header_case_insensitive(headers, key):
    if not headers:
        return None
    target = key.lower()
    for header_key, value in headers.items():
        if header_key.lower() == target:
            return value
    return None


def _verify_line_signature(channel_secret, body_bytes, signature):
    digest = hmac.new(channel_secret.encode("utf-8"), body_bytes, hashlib.sha256).digest()
    expected_signature = base64.b64encode(digest).decode("utf-8")
    return hmac.compare_digest(expected_signature, signature or "")


def _reply_message(channel_access_token, reply_token, text):
    payload = {
        "replyToken": reply_token,
        "messages": [{"type": "text", "text": text}],
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        LINE_REPLY_API,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {channel_access_token}",
        },
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.status


def lambda_handler(event, context):
    del context

    channel_secret = os.environ.get("LINE_CHANNEL_SECRET")
    channel_access_token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")

    if not channel_secret or not channel_access_token:
        return _json_response(
            500,
            {"error": "LINE_CHANNEL_SECRET and LINE_CHANNEL_ACCESS_TOKEN are required"},
        )

    raw_body = event.get("body", "") if isinstance(event, dict) else ""
    if isinstance(raw_body, str):
        body_bytes = raw_body.encode("utf-8")
    else:
        body_bytes = raw_body or b""

    if event.get("isBase64Encoded"):
        body_bytes = base64.b64decode(body_bytes)

    signature = _get_header_case_insensitive(event.get("headers", {}), "x-line-signature")
    if not _verify_line_signature(channel_secret, body_bytes, signature):
        return _json_response(401, {"error": "invalid signature"})

    try:
        body = json.loads(body_bytes.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return _json_response(400, {"error": "invalid json"})

    events = body.get("events", [])
    for line_event in events:
        if line_event.get("type") != "message":
            continue
        message = line_event.get("message", {})
        if message.get("type") != "text":
            continue
        reply_token = line_event.get("replyToken")
        if not reply_token:
            continue
        incoming_text = message.get("text", "")
        _reply_message(channel_access_token, reply_token, f"You said: {incoming_text}")

    return _json_response(200, {"ok": True})


