import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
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
    return parse_numeric_input(input_fn(prompt))


def parse_numeric_input(value: str) -> int | None:
    value = value.translate(FULL_WIDTH_DIGITS)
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
    settings = load_settings(data_dir)
    settings_path = data_dir / "settings.json"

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
    return save_birthdate(data_dir, month, day)


def load_settings(data_dir: Path) -> dict[str, object]:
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
    return settings


def save_birthdate(data_dir: Path, month: int, day: int) -> str:
    if (
        isinstance(month, bool)
        or not isinstance(month, int)
        or isinstance(day, bool)
        or not isinstance(day, int)
    ):
        raise ValueError(INVALID_BIRTHDATE_MESSAGE)
    try:
        date(2000, month, day)
    except ValueError as error:
        raise ValueError(INVALID_BIRTHDATE_MESSAGE) from error

    zodiac = zodiac_for_birthdate(month, day, data_dir)
    settings = load_settings(data_dir)
    settings.update(
        {"birth_month": month, "birth_day": day, "zodiac": zodiac}
    )
    write_json(data_dir / "settings.json", settings)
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


def history_in_chronological_order(
    records: list[dict[str, str]],
) -> list[dict[str, str]]:
    return sorted(records, key=lambda record: date.fromisoformat(record["date"]))


def daily_fortune(
    data_dir: Path, zodiac: str, today: date | None = None
) -> dict[str, str]:
    today = today or current_date()
    messages = read_messages(data_dir)
    records = load_history(data_dir)
    cutoff = one_year_ago(today)
    records = [record for record in records if date.fromisoformat(record["date"]) >= cutoff]

    today_text = today.isoformat()
    for record in records:
        if record["date"] == today_text and record["zodiac"] == zodiac:
            write_json(data_dir / "history.json", {"records": records})
            return record

    message = random.choice(messages)
    record = {"date": today_text, "zodiac": zodiac, "message": message}
    records.append(record)
    write_json(data_dir / "history.json", {"records": records})
    return record


def run(
    data_dir: Path = PROJECT_DIR / "data",
    today: date | None = None,
    input_fn: Callable[[str], str] = input,
) -> str:
    zodiac = load_zodiac(data_dir, input_fn)
    record = daily_fortune(data_dir, zodiac, today)
    return f"{record['date']} {record['zodiac']}: {record['message']}"


class AstrologyApp:
    background = "#eeeeee"
    surface = "#ffffff"
    text = "#303030"
    muted_text = "#666666"
    accent = "#555555"

    def __init__(self, root: tk.Tk, data_dir: Path = PROJECT_DIR / "data") -> None:
        self.root = root
        self.data_dir = data_dir
        self.root.title("占星術")
        self.root.geometry("900x700")
        self.root.minsize(640, 500)
        self.root.configure(bg=self.background)

        style = ttk.Style(self.root)
        style.configure(
            "Horoscope.Treeview",
            background=self.surface,
            fieldbackground=self.surface,
            foreground=self.text,
            rowheight=30,
        )
        style.configure(
            "Horoscope.Treeview.Heading",
            background="#dddddd",
            foreground=self.text,
            font=("", 10, "bold"),
        )

    def start(self) -> None:
        settings = load_settings(self.data_dir)
        if "birth_month" in settings and "birth_day" in settings:
            self.show_main()
        else:
            self.show_birthdate_form()

    def clear_screen(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()

    def show_birthdate_form(self, settings: dict[str, object] | None = None) -> None:
        self.clear_screen()
        settings = settings or {}
        container = tk.Frame(self.root, bg=self.background, padx=36, pady=36)
        container.pack(expand=True)
        card = tk.Frame(container, bg=self.surface, padx=32, pady=28)
        card.pack()

        tk.Label(
            card,
            text="誕生日を設定",
            bg=self.surface,
            fg=self.text,
            font=("", 20, "bold"),
        ).pack(anchor="w", pady=(0, 8))
        tk.Label(
            card,
            text="誕生月と誕生日を入力してください（年は不要です）。",
            bg=self.surface,
            fg=self.muted_text,
            wraplength=420,
        ).pack(anchor="w", pady=(0, 20))

        fields = tk.Frame(card, bg=self.surface)
        fields.pack(anchor="w")
        tk.Label(fields, text="誕生月", bg=self.surface, fg=self.text).grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=8
        )
        self.month_entry = tk.Entry(fields, width=8, font=("", 12))
        self.month_entry.grid(row=0, column=1, sticky="w", pady=8)
        tk.Label(fields, text="月", bg=self.surface, fg=self.text).grid(
            row=0, column=2, sticky="w", padx=(6, 20)
        )
        tk.Label(fields, text="誕生日", bg=self.surface, fg=self.text).grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=8
        )
        self.day_entry = tk.Entry(fields, width=8, font=("", 12))
        self.day_entry.grid(row=1, column=1, sticky="w", pady=8)
        tk.Label(fields, text="日", bg=self.surface, fg=self.text).grid(
            row=1, column=2, sticky="w", padx=(6, 20)
        )

        if isinstance(settings.get("birth_month"), int):
            self.month_entry.insert(0, str(settings["birth_month"]))
        if isinstance(settings.get("birth_day"), int):
            self.day_entry.insert(0, str(settings["birth_day"]))

        tk.Button(
            card,
            text="保存して続ける" if not settings else "保存",
            command=self.save_birthdate,
            bg=self.accent,
            fg=self.surface,
            activebackground="#444444",
            activeforeground=self.surface,
            relief="flat",
            padx=18,
            pady=8,
        ).pack(anchor="e", pady=(20, 0))

    def save_birthdate(self) -> None:
        month = parse_numeric_input(self.month_entry.get())
        day = parse_numeric_input(self.day_entry.get())
        if month is None or day is None:
            messagebox.showerror("入力エラー", INVALID_BIRTHDATE_MESSAGE, parent=self.root)
            return

        try:
            save_birthdate(self.data_dir, month, day)
        except (OSError, ValueError) as error:
            messagebox.showerror("保存エラー", str(error), parent=self.root)
            return
        self.show_main()

    def show_settings(self) -> None:
        try:
            settings = load_settings(self.data_dir)
        except (OSError, ValueError) as error:
            messagebox.showerror("設定エラー", str(error), parent=self.root)
            return
        self.show_birthdate_form(settings)
        tk.Button(
            self.root,
            text="戻る",
            command=self.show_main,
            bg=self.background,
            fg=self.text,
            relief="flat",
            padx=14,
            pady=6,
        ).pack(anchor="e", padx=24, pady=(0, 16))

    def show_main(self) -> None:
        try:
            zodiac = load_zodiac(self.data_dir)
            record = daily_fortune(self.data_dir, zodiac)
            records = history_in_chronological_order(load_history(self.data_dir))
        except (OSError, ValueError) as error:
            messagebox.showerror("読み込みエラー", str(error), parent=self.root)
            return

        self.clear_screen()
        content = tk.Frame(self.root, bg=self.background, padx=28, pady=22)
        content.pack(fill="both", expand=True)

        header = tk.Frame(content, bg=self.background)
        header.pack(fill="x", pady=(0, 18))
        tk.Label(
            header,
            text="今日の星占い",
            bg=self.background,
            fg=self.text,
            font=("", 22, "bold"),
        ).pack(side="left")
        tk.Button(
            header,
            text="⚙",
            command=self.show_settings,
            bg=self.background,
            fg=self.text,
            activebackground="#dddddd",
            relief="flat",
            font=("", 18),
            width=3,
            cursor="hand2",
        ).pack(side="right")

        fortune = tk.Frame(content, bg=self.surface, padx=24, pady=20)
        fortune.pack(fill="x", pady=(0, 20))
        tk.Label(
            fortune,
            text=f"{record['date']}　{record['zodiac']}",
            bg=self.surface,
            fg=self.text,
            font=("", 16, "bold"),
        ).pack(anchor="w")
        tk.Label(
            fortune,
            text=record["message"],
            bg=self.surface,
            fg=self.text,
            font=("", 12),
            justify="left",
            wraplength=780,
        ).pack(anchor="w", pady=(12, 0))

        tk.Label(
            content,
            text="履歴",
            bg=self.background,
            fg=self.text,
            font=("", 16, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        history_frame = tk.Frame(content, bg=self.background)
        history_frame.pack(fill="both", expand=True)
        columns = ("date", "zodiac", "message")
        tree = ttk.Treeview(
            history_frame,
            columns=columns,
            show="headings",
            style="Horoscope.Treeview",
        )
        tree.heading("date", text="日付")
        tree.heading("zodiac", text="星座")
        tree.heading("message", text="メッセージ")
        tree.column("date", width=120, minwidth=110, stretch=False, anchor="center")
        tree.column("zodiac", width=100, minwidth=90, stretch=False, anchor="center")
        tree.column("message", width=560, minwidth=220, stretch=True)

        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        for history_record in records:
            tree.insert(
                "",
                "end",
                values=(
                    history_record["date"],
                    history_record["zodiac"],
                    history_record["message"],
                ),
            )


def main() -> None:
    root = tk.Tk()
    app = AstrologyApp(root)
    try:
        app.start()
    except (OSError, ValueError) as error:
        messagebox.showerror("起動エラー", str(error), parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
