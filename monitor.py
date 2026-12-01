import os
import re
import urllib.request
from pathlib import Path

SEARCH_URL = (
    "https://okepi.net/bbs/posting/index?"
    "Searching=false&Keyword=THE+BEE&ExConditionalPost=true"
    "&Region=&MainCategory=&SubCategory=&PDateFrom="
    "&__Invariant=PDateFrom&PDateTo=&PriceRank=&PDateFrom="
    "&__Invariant=PDateFrom&PDateTo=&__Invariant=PDateTo"
    "&TimeZone=&PriceRank=&Num=&TradeType=1"
    "&SortKey=UpdateTimeDesc"
)

STATE_FILE = Path("seen_ids.txt")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC")

if not NTFY_TOPIC:
    raise RuntimeError("NTFY_TOPIC が設定されていません")

# 検索結果ページを取得
request = urllib.request.Request(
    SEARCH_URL,
    headers={"User-Agent": "Mozilla/5.0"}
)

with urllib.request.urlopen(request, timeout=30) as response:
    html = response.read().decode("utf-8", errors="replace")

# 投稿番号を抽出
found_ids = set(
    re.findall(r"/bbs/posting/detail/(\d+)", html)
)

if not found_ids:
    raise RuntimeError(
        "投稿番号を取得できませんでした。ページ構造やアクセス制限を確認してください。"
    )

# 初回は現在の投稿を既読として登録
if not STATE_FILE.exists():
    STATE_FILE.write_text(
        "\n".join(sorted(found_ids)) + "\n",
        encoding="utf-8"
    )
    print(f"初回登録完了。既読投稿: {len(found_ids)}件")
    raise SystemExit(0)

seen_ids = set(STATE_FILE.read_text(encoding="utf-8").splitlines())
new_ids = found_ids - seen_ids

# 新着があればntfyへ通知
for post_id in sorted(new_ids):
    message = (
        "おけぴにTHE BEEの新着投稿がありました！\n"
        f"https://okepi.net/bbs/posting/detail/{post_id}"
    )

    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": "THE BEE 新着投稿".encode("utf-8")},
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        print(f"通知送信: {post_id} / HTTP {response.status}")

# 通知成功後に既読として保存
if new_ids:
    all_ids = seen_ids | found_ids
    STATE_FILE.write_text(
        "\n".join(sorted(all_ids)) + "\n",
        encoding="utf-8"
    )
    print(f"新着 {len(new_ids)}件を登録しました")
else:
    print("新着投稿はありません")