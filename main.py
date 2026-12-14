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
INVALID_BIRTHDATE_MESSAGE = "日付の入力が間違っています。正しい日付を入力してください"
FULL_WIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")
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


def read_birthdate(input_fn: Callable[[str], str] = input) -> tuple[int, int]:
    print("はじめまして。誕生月と誕生日を入力してください（年は不要です）。")
    while True:
        month = read_numeric_input(input_fn, "誕生月を入力してください: ")
        if month is None or not 1 <= month <= 12:
            print(INVALID_BIRTHDATE_MESSAGE)
            continue

        while True:
            day = read_numeric_input(input_fn, "誕生日を入力してください: ")
            if day is not None and 1 <= day <= 31:
                try:
                    date(2000, month, day)
                except ValueError:
                    pass
                else:
                    return month, day
            print(INVALID_BIRTHDATE_MESSAGE)


def read_numeric_input(
    input_fn: Callable[[str], str], prompt: str
) -> int | None:
    value = input_fn(prompt).translate(FULL_WIDTH_DIGITS)
    digits = "".join(character for character in value if "0" <= character <= "9")
    try:
        return int(digits) if digits else None
    except ValueError:
        return None


def read_zodiac_ranges(data_dir: Path) -> dict[str, tuple[int, int]]:
    path = data_dir / "zodiac_ranges.json"
    if not path.is_file():
        raise FileNotFoundError(f"星座範囲ファイルがありません: {path}")
    try:
        ranges = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"星座範囲ファイルのJSON形式が正しくありません: {path}") from error
    if not isinstance(ranges, dict) or set(ranges) != set(ZODIAC_SIGNS):
        raise ValueError(f"星座範囲ファイルの形式が正しくありません: {path}")

    parsed_ranges: dict[str, tuple[int, int]] = {}
    for sign in ZODIAC_SIGNS:
        bounds = ranges[sign]
        if not isinstance(bounds, dict):
            raise ValueError(f"星座範囲ファイルの形式が正しくありません: {path}")
        try:
            start = date.fromisoformat(f"2000-{bounds['start']}")
            end = date.fromisoformat(f"2000-{bounds['end']}")
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"星座範囲ファイルの形式が正しくありません: {path}") from error
        parsed_ranges[sign] = (
            start.month * 100 + start.day,
            end.month * 100 + end.day,
        )
    return parsed_ranges


def zodiac_for_birthdate(month: int, day: int, data_dir: Path) -> str:
    birthdate = month * 100 + day
    matches: list[str] = []
    for sign, (start, end) in read_zodiac_ranges(data_dir).items():
        if start <= end:
            if start <= birthdate <= end:
                matches.append(sign)
        elif birthdate >= start or birthdate <= end:
            matches.append(sign)
    if len(matches) != 1:
        raise ValueError(
            f"星座範囲ファイルの日付範囲が正しくありません: "
            f"{data_dir / 'zodiac_ranges.json'}"
        )
    return matches[0]


def load_zodiac(
    data_dir: Path, input_fn: Callable[[str], str] = input
) -> str:
    settings_path = data_dir / "settings.json"
    settings: dict[str, object] = {}
    if settings_path.is_file():
        try:
            loaded_settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"設定ファイルのJSON形式が正しくありません: {settings_path}") from error
        if not isinstance(loaded_settings, dict):
            raise ValueError(f"設定ファイルはJSONオブジェクトである必要があります: {settings_path}")
        settings = loaded_settings

    if "birth_month" in settings and "birth_day" in settings:
        month = settings["birth_month"]
        day = settings["birth_day"]
        if (
            isinstance(month, bool)
            or not isinstance(month, int)
            or isinstance(day, bool)
            or not isinstance(day, int)
        ):
            raise ValueError(f"設定された誕生日が不正です: {settings_path}")
        try:
            date(2000, month, day)
        except ValueError as error:
            raise ValueError(f"設定された誕生日が不正です: {settings_path}") from error
        zodiac = settings.get("zodiac")
        if zodiac is not None and zodiac != "":
            if zodiac not in ZODIAC_SIGNS:
                raise ValueError(f"設定された星座が不正です: {zodiac}")
            return zodiac
        raise ValueError(f"誕生日に対応する星座が設定されていません: {settings_path}")

    month, day = read_birthdate(input_fn)
    zodiac = zodiac_for_birthdate(month, day, data_dir)
    settings.update(
        {"birth_month": month, "birth_day": day, "zodiac": zodiac}
    )
    write_json(settings_path, settings)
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
