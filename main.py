import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable


ZODIAC_SIGNS = (
    "牡羊座",
    "牡牛座",
    "双子座",
    "蟹座",
    "獅子座",
    "乙女座",
    "天秤座",
    "蠍座",
    "射手座",
    "山羊座",
    "水瓶座",
    "魚座",
)
JAPAN_TIMEZONE = timezone(timedelta(hours=9))
PROJECT_DIR = Path(__file__).resolve().parent


def current_date() -> date:
    return datetime.now(JAPAN_TIMEZONE).date()


def one_year_ago(today: date) -> date:
    try:
        return today.replace(year=today.year - 1)
    except ValueError:
        return today.replace(year=today.year - 1, day=28)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def read_messages(data_dir: Path) -> list[str]:
    path = data_dir / "messages.txt"
    if not path.is_file():
        raise FileNotFoundError(f"メッセージファイルがありません: {path}")

    messages = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    if len(messages) != 366 or any(not message for message in messages):
        raise ValueError("messages.txtには空行なしで366件のメッセージが必要です。")
    return messages


def choose_zodiac(input_fn: Callable[[str], str] = input) -> str:
    print("はじめまして。まずは最初にあなたの星座を選んでください。")
    for number, sign in enumerate(ZODIAC_SIGNS, start=1):
        print(f"{number}. {sign}")

    while True:
        selection = input_fn("番号または星座名を入力してください: ").strip()
        if selection.isdigit() and 1 <= int(selection) <= len(ZODIAC_SIGNS):
            return ZODIAC_SIGNS[int(selection) - 1]
        if selection in ZODIAC_SIGNS:
            return selection
        print("一覧にある番号または星座名を入力してください。")


def load_zodiac(
    data_dir: Path, input_fn: Callable[[str], str] = input
) -> str:
    settings_path = data_dir / "settings.json"
    if settings_path.is_file():
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"設定ファイルのJSON形式が正しくありません: {settings_path}") from error
        if not isinstance(settings, dict):
            raise ValueError(f"設定ファイルはJSONオブジェクトである必要があります: {settings_path}")
        zodiac = settings.get("zodiac")
        if zodiac is not None and zodiac != "":
            if zodiac not in ZODIAC_SIGNS:
                raise ValueError(f"設定された星座が不正です: {zodiac}")
            return zodiac

    zodiac = choose_zodiac(input_fn)
    write_json(settings_path, {"zodiac": zodiac})
    return zodiac


def load_history(data_dir: Path) -> list[dict[str, str]]:
    history_path = data_dir / "history.json"
    if not history_path.exists():
        return []
    try:
        history = json.loads(history_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"記録ファイルのJSON形式が正しくありません: {history_path}") from error
    if not isinstance(history, dict) or not isinstance(history.get("records"), list):
        raise ValueError(f"記録ファイルの形式が正しくありません: {history_path}")

    records = history["records"]
    for record in records:
        if not isinstance(record, dict):
            raise ValueError(f"記録ファイルの形式が正しくありません: {history_path}")
        if (
            not isinstance(record.get("date"), str)
            or not isinstance(record.get("zodiac"), str)
            or not isinstance(record.get("message"), str)
        ):
            raise ValueError(f"記録ファイルの形式が正しくありません: {history_path}")
        try:
            date.fromisoformat(record["date"])
        except ValueError as error:
            raise ValueError(f"記録の日付が正しくありません: {record['date']}") from error
    return records


def run(
    data_dir: Path = PROJECT_DIR / "data",
    today: date | None = None,
    input_fn: Callable[[str], str] = input,
) -> str:
    today = today or current_date()
    messages = read_messages(data_dir)
    zodiac = load_zodiac(data_dir, input_fn)
    records = load_history(data_dir)
    cutoff = one_year_ago(today)
    records = [record for record in records if date.fromisoformat(record["date"]) >= cutoff]

    today_text = today.isoformat()
    for record in records:
        if record["date"] == today_text and record["zodiac"] == zodiac:
            write_json(data_dir / "history.json", {"records": records})
            return f"{today_text} {zodiac}: {record['message']}"

    message = random.choice(messages)
    records.append({"date": today_text, "zodiac": zodiac, "message": message})
    write_json(data_dir / "history.json", {"records": records})
    return f"{today_text} {zodiac}: {message}"


def main() -> None:
    try:
        print(run())
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
