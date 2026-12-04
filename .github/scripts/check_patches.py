"""patches/ の中のパッチファイルを検査する。

- ファイル名: V<年>.<月>.<日>.<連番3桁>__<説明>.sql の形になっているか
- 文字コード: BOMなしのUTF-8になっているか

使い方: python3 .github/scripts/check_patches.py [検査するフォルダ（省略時は patches）]
問題が1つでもあれば終了コード1で終わる。
"""

import datetime
import os
import re
import sys
from pathlib import Path

# 例: V2026.04.01.001__fix_common_master.sql
# Flywayは拡張子の大文字・小文字を区別しない（.SQL も当たる）が、先頭の V は区別する
NAME_RULE = "V<年>.<月>.<日>.<連番3桁>__<説明>.sql"
NAME_PATTERN = re.compile(r"^V(\d{4})\.(\d{2})\.(\d{2})\.(\d{3})__(.+)(?i:\.sql)$")

# 空のフォルダをGitに残すためのファイルなど、パッチではないもの
IGNORED_NAMES = {".gitkeep"}

UTF8_BOM = b"\xef\xbb\xbf"


def check_name(path: Path) -> list[str]:
    m = NAME_PATTERN.match(path.name)
    if not m:
        return [
            f"ファイル名が {NAME_RULE} の形になっていません"
            "（例: V2026.04.01.001__fix_common_master.sql）"
        ]
    year, month, day = (int(g) for g in m.group(1, 2, 3))
    try:
        datetime.date(year, month, day)
    except ValueError:
        return [f"バージョンの日付 {m.group(1)}.{m.group(2)}.{m.group(3)} が存在しない日付です"]
    return []


def check_encoding(path: Path) -> list[str]:
    data = path.read_bytes()
    # BOMはFlywayでは問題になりませんが、psqlなどほかのツールで流すと
    # 先頭の文でエラーになるため、BOMなしにそろえます
    if data.startswith(UTF8_BOM):
        return ["UTF-8のBOMが付いています。BOMなしのUTF-8で保存し直してください"]
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as e:
        line = data[: e.start].count(b"\n") + 1
        return [
            f"{line}行目がUTF-8として読めません。Shift_JISなどで保存されている可能性があります。"
            "UTF-8で保存し直してください"
        ]
    return []


def report(path: Path, message: str) -> None:
    print(f"NG  {path}: {message}")
    # GitHub Actions上では、プルリクエストの該当ファイルにエラーとして表示する
    if os.environ.get("GITHUB_ACTIONS") == "true":
        escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::error file={path.as_posix()}::{escaped}")


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "patches")
    if not root.is_dir():
        print(f"フォルダ {root} が見つかりません")
        return 1

    files = sorted(p for p in root.rglob("*") if p.is_file() and p.name not in IGNORED_NAMES)
    problems = 0
    for path in files:
        messages = check_name(path) + check_encoding(path)
        for message in messages:
            report(path, message)
        if not messages:
            print(f"OK  {path}")
        problems += len(messages)

    print()
    print(f"{len(files)}件のファイルを検査し、問題は{problems}件でした。")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
