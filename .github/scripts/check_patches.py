"""patches/ の中のパッチファイルと flyway.toml を検査する。

- ファイル名: V<年>.<月>.<日>.<連番3桁>__<説明>.sql の形になっているか
- 文字コード: BOMなしのUTF-8になっているか
- locations: flyway.toml のどの locations にも含まれないフォルダやファイルがないか

使い方: python3 .github/scripts/check_patches.py [パッチのフォルダ] [設定ファイル]
（省略時は patches と flyway.toml）
問題が1つでもあれば終了コード1で終わる。
"""

import datetime
import os
import re
import sys
import tomllib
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


def load_locations(config: Path) -> list[Path]:
    """[flyway] と各 [environments.<団体>.flyway] の locations から、filesystem: のものを集める。"""
    with config.open("rb") as f:
        data = tomllib.load(f)
    entries = list(data.get("flyway", {}).get("locations", []))
    for env in data.get("environments", {}).values():
        entries += env.get("flyway", {}).get("locations", [])
    return [
        (config.parent / entry.removeprefix("filesystem:")).resolve()
        for entry in entries
        if entry.startswith("filesystem:")
    ]


def classify(folder: Path, locations: list[Path]) -> list[tuple[Path, bool]]:
    """folder の中身を、locations に含まれるか（Flywayが読むか）で分ける。

    Flywayは locations の下をサブフォルダまで読むので、locations かその下にあれば含まれる。
    locations がさらに奥のフォルダを指しているときは、中に入って調べる。
    """
    result = []
    for child in sorted(folder.iterdir()):
        if child.name in IGNORED_NAMES:
            continue
        resolved = child.resolve()
        if any(resolved.is_relative_to(loc) for loc in locations):
            result.append((child, True))
        elif child.is_dir() and any(loc.is_relative_to(resolved) for loc in locations):
            result += classify(child, locations)
        else:
            result.append((child, False))
    return result


def report(path: Path, message: str, annotate: Path | None = None) -> None:
    print(f"NG  {path}: {message}")
    # GitHub Actions上では、プルリクエストの該当ファイルにエラーとして表示する
    if os.environ.get("GITHUB_ACTIONS") == "true":
        target = (annotate or path).as_posix()
        text = message if annotate is None else f"{path.as_posix()}: {message}"
        escaped = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::error file={target}::{escaped}")


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "patches")
    config = Path(sys.argv[2] if len(sys.argv) > 2 else "flyway.toml")
    if not root.is_dir():
        print(f"フォルダ {root} が見つかりません")
        return 1
    if not config.is_file():
        print(f"設定ファイル {config} が見つかりません")
        return 1

    problems = 0

    print("== ファイル名と文字コード")
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.name not in IGNORED_NAMES)
    for path in files:
        messages = check_name(path) + check_encoding(path)
        for message in messages:
            report(path, message)
        if not messages:
            print(f"OK  {path}")
        problems += len(messages)

    print()
    print(f"== {config} の locations")
    try:
        locations = load_locations(config)
    except tomllib.TOMLDecodeError as e:
        report(config, f"TOMLとして読めません（{e}）")
        return 1
    for path, included in classify(root, locations):
        if included:
            print(f"OK  {path}")
        elif path.is_dir():
            problems += 1
            report(
                path,
                f"{config} のどの locations にも書かれていないフォルダです。"
                "中のパッチはどの団体にも当たりません。団体のフォルダなら locations に足してください",
                annotate=config,
            )
        else:
            problems += 1
            report(
                path,
                f"{config} のどの locations にも含まれない場所にあり、どの団体にも当たりません。"
                "団体のフォルダに移してください",
            )

    print()
    print(f"{len(files)}件のパッチと {config} を検査し、問題は{problems}件でした。")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
