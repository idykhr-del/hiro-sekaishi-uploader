#!/usr/bin/env python3
"""Upload a video to your own YouTube channel with the YouTube Data API v3.

Personal tool for the channel 「ヒロ先生の世界史教室」.
Only requests the youtube.upload scope and only acts on the signed-in channel.

Usage:
    python upload.py --file video.mp4 --title "タイトル" \
        --description-file desc.txt --tags 世界史,学び直し \
        --thumbnail thumb.jpg --privacy private

First run opens a browser for Google sign-in. Pick the channel
「ヒロ先生の世界史教室」 on the account chooser.
"""

import argparse
import http.client
import random
import sys
import time
from pathlib import Path

import httplib2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
HERE = Path(__file__).resolve().parent
CLIENT_SECRET = HERE / "client_secret.json"
TOKEN = HERE / "token.json"

RETRIABLE_STATUS = {500, 502, 503, 504}
RETRIABLE_EXC = (httplib2.HttpLib2Error, IOError, http.client.NotConnected,
                 http.client.IncompleteRead, http.client.ImproperConnectionState,
                 http.client.CannotSendRequest, http.client.CannotSendHeader,
                 http.client.ResponseNotReady, http.client.BadStatusLine)
MAX_RETRIES = 8

# 27 = Education
DEFAULT_CATEGORY = "27"


def get_credentials() -> Credentials:
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not CLIENT_SECRET.exists():
            sys.exit(f"client_secret.json が見つかりません: {CLIENT_SECRET}\n"
                     "Google Cloud でダウンロードした JSON をこの名前で置いてください。")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent")
    TOKEN.write_text(creds.to_json())
    try:
        TOKEN.chmod(0o600)
    except OSError:
        pass
    return creds


def resumable_upload(request):
    response, retry = None, 0
    while response is None:
        error = None
        try:
            status, response = request.next_chunk()
            if status:
                print(f"  アップロード中… {int(status.progress() * 100)}%")
        except HttpError as e:
            if e.resp.status in RETRIABLE_STATUS:
                error = f"HTTP {e.resp.status}"
            else:
                raise
        except RETRIABLE_EXC as e:
            error = repr(e)
        if error:
            retry += 1
            if retry > MAX_RETRIES:
                sys.exit(f"リトライ上限に達しました: {error}")
            wait = random.random() * (2 ** retry)
            print(f"  {error} — {wait:.1f}秒後に再試行 ({retry}/{MAX_RETRIES})")
            time.sleep(wait)
    return response


def main():
    p = argparse.ArgumentParser(description="自分のチャンネルに動画をアップロードする")
    p.add_argument("--file", required=True, help="動画ファイル")
    p.add_argument("--title", required=True, help="タイトル（100文字まで）")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--description", default="", help="説明文")
    g.add_argument("--description-file", help="説明文を書いたテキストファイル")
    p.add_argument("--tags", default="", help="カンマ区切りのタグ")
    p.add_argument("--category", default=DEFAULT_CATEGORY, help="カテゴリID（既定 27=教育）")
    p.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"],
                   help="公開設定（既定 private）")
    p.add_argument("--publish-at", help="予約公開の日時 ISO8601（例 2027-01-10T19:00:00+09:00）。"
                                         "指定すると privacy は private で送信されます")
    p.add_argument("--thumbnail", help="サムネイル画像（jpg/png, 2MB以下）")
    p.add_argument("--made-for-kids", action="store_true", help="子ども向けとして申告する")
    a = p.parse_args()

    video = Path(a.file)
    if not video.exists():
        sys.exit(f"動画ファイルが見つかりません: {video}")
    if len(a.title) > 100:
        sys.exit("タイトルは100文字以内にしてください")
    description = Path(a.description_file).read_text(encoding="utf-8") if a.description_file else a.description

    status = {"privacyStatus": a.privacy, "selfDeclaredMadeForKids": a.made_for_kids}
    if a.publish_at:
        status["privacyStatus"] = "private"
        status["publishAt"] = a.publish_at

    body = {
        "snippet": {
            "title": a.title,
            "description": description,
            "tags": [t.strip() for t in a.tags.split(",") if t.strip()],
            "categoryId": a.category,
            "defaultLanguage": "ja",
            "defaultAudioLanguage": "ja",
        },
        "status": status,
    }

    youtube = build("youtube", "v3", credentials=get_credentials())
    print(f"アップロード開始: {video.name}")
    media = MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = resumable_upload(req)
    vid = resp["id"]
    print(f"完了: https://youtu.be/{vid}  (privacy={resp['status']['privacyStatus']})")

    if a.thumbnail:
        try:
            youtube.thumbnails().set(videoId=vid, media_body=MediaFileUpload(a.thumbnail)).execute()
            print("サムネイルを設定しました")
        except HttpError as e:
            print(f"サムネイルの設定に失敗しました: {e}")

    if status["privacyStatus"] != "private" or a.publish_at:
        print("注意: API監査が通るまでは、APIでアップロードした動画は非公開に固定されます。")


if __name__ == "__main__":
    main()
