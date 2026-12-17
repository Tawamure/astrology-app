from contextlib import redirect_stdout
from io import StringIO
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import main


class HoroscopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temporary_directory.name)
        (self.data_dir / "messages.txt").write_text(
            "\n".join(
                f"今日は心を落ち着けて、自分の歩幅を大切に。"
                f"焦らなくても、答えは少しずつ見えてきます。{number}"
                for number in range(366)
            ),
            encoding="utf-8",
        )
        (self.data_dir / "zodiac_ranges.json").write_text(
            json.dumps(
                {
                    "牡羊座": {"start": "03-21", "end": "04-19"},
                    "牡牛座": {"start": "04-20", "end": "05-20"},
                    "双子座": {"start": "05-21", "end": "06-20"},
                    "蟹座": {"start": "06-21", "end": "07-22"},
                    "獅子座": {"start": "07-23", "end": "08-22"},
                    "乙女座": {"start": "08-23", "end": "09-22"},
                    "天秤座": {"start": "09-23", "end": "10-22"},
                    "蠍座": {"start": "10-23", "end": "11-21"},
                    "射手座": {"start": "11-22", "end": "12-21"},
                    "山羊座": {"start": "12-22", "end": "01-19"},
                    "水瓶座": {"start": "01-20", "end": "02-18"},
                    "魚座": {"start": "02-19", "end": "03-20"},
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (self.data_dir / "settings.json").write_text(
            json.dumps(
                {"birth_month": 3, "birth_day": 21, "zodiac": "牡羊座"},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_saves_and_reuses_same_daily_message(self) -> None:
        day = date(2026, 12, 12)
        first_result = main.run(self.data_dir, day)
        second_result = main.run(self.data_dir, day)

        self.assertEqual(first_result, second_result)
        self.assertTrue(first_result.startswith("2026-12-12 牡羊座: "))
        history = json.loads((self.data_dir / "history.json").read_text(encoding="utf-8"))
        self.assertEqual(len(history["records"]), 1)
        self.assertEqual(history["records"][0]["message"], first_result.split(": ", 1)[1])

    def test_prompts_and_saves_birthdate_and_zodiac_when_settings_are_missing(self) -> None:
        (self.data_dir / "settings.json").unlink()
        inputs = iter(["4", "20"])
        result = main.run(
            self.data_dir, date(2026, 12, 12), lambda _prompt: next(inputs)
        )

        self.assertTrue(result.startswith("2026-12-12 牡牛座: "))
        settings = json.loads((self.data_dir / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(
            settings,
            {"birth_month": 4, "birth_day": 20, "zodiac": "牡牛座"},
        )

    def test_saves_capricorn_for_january_sixteenth(self) -> None:
        (self.data_dir / "settings.json").unlink()
        inputs = iter(["1", "16"])
        result = main.run(
            self.data_dir, date(2026, 12, 12), lambda _prompt: next(inputs)
        )

        self.assertTrue(result.startswith("2026-12-12 山羊座: "))
        settings = json.loads((self.data_dir / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["zodiac"], "山羊座")
        self.assertEqual((settings["birth_month"], settings["birth_day"]), (1, 16))

    def test_migrates_existing_zodiac_only_settings(self) -> None:
        (self.data_dir / "settings.json").write_text(
            json.dumps({"zodiac": "牡羊座"}, ensure_ascii=False),
            encoding="utf-8",
        )
        inputs = iter(["1", "16"])

        zodiac = main.load_zodiac(self.data_dir, lambda _prompt: next(inputs))

        self.assertEqual(zodiac, "山羊座")
        settings = json.loads((self.data_dir / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["zodiac"], "山羊座")
        self.assertEqual((settings["birth_month"], settings["birth_day"]), (1, 16))

    def test_zodiac_boundaries_and_february_29(self) -> None:
        for month, day, expected in (
            (12, 22, "山羊座"),
            (1, 19, "山羊座"),
            (1, 20, "水瓶座"),
            (2, 29, "魚座"),
        ):
            with self.subTest(month=month, day=day):
                (self.data_dir / "settings.json").unlink()
                inputs = iter([str(month), str(day)])
                zodiac = main.load_zodiac(
                    self.data_dir, lambda _prompt: next(inputs)
                )
                self.assertEqual(zodiac, expected)

    def test_invalid_dates_and_non_numeric_input_are_reported_and_retried(self) -> None:
        (self.data_dir / "settings.json").unlink()
        inputs = iter(["13", "2", "30", "28"])
        output = StringIO()
        with redirect_stdout(output):
            zodiac = main.load_zodiac(
                self.data_dir, lambda _prompt: next(inputs)
            )

        self.assertEqual(zodiac, "魚座")
        self.assertEqual(output.getvalue().count(main.INVALID_BIRTHDATE_MESSAGE), 2)

        (self.data_dir / "settings.json").unlink()
        inputs = iter(["abc", "１月", "１６日"])
        output = StringIO()
        with redirect_stdout(output):
            zodiac = main.load_zodiac(
                self.data_dir, lambda _prompt: next(inputs)
            )
        self.assertEqual(zodiac, "山羊座")
        self.assertEqual(output.getvalue().count(main.INVALID_BIRTHDATE_MESSAGE), 1)

    def test_next_run_uses_saved_zodiac_without_prompting(self) -> None:
        (self.data_dir / "settings.json").unlink()
        inputs = iter(["1", "16"])
        first_result = main.run(
            self.data_dir, date(2026, 12, 12), lambda _prompt: next(inputs)
        )
        second_result = main.run(
            self.data_dir,
            date(2026, 12, 12),
            lambda _prompt: self.fail("保存済みの誕生日を再入力させない"),
        )

        self.assertEqual(first_result, second_result)
        self.assertTrue(second_result.startswith("2026-12-12 山羊座: "))

    def test_prunes_records_older_than_one_year_but_keeps_cutoff(self) -> None:
        (self.data_dir / "history.json").write_text(
            json.dumps(
                {
                    "records": [
                        {"date": "2025-12-11", "zodiac": "牡牛座", "message": "古い記録"},
                        {"date": "2025-12-12", "zodiac": "牡牛座", "message": "境界の記録"},
                    ]
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        main.run(self.data_dir, date(2026, 12, 12))

        history = json.loads((self.data_dir / "history.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [record["date"] for record in history["records"]],
            ["2025-12-12", "2026-12-12"],
        )

    def test_requires_exactly_366_nonempty_messages(self) -> None:
        (self.data_dir / "messages.txt").write_text(
            "\n".join(f"メッセージ{number}" for number in range(365)),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "366件"):
            main.read_messages(self.data_dir)

    def test_messages_are_between_40_and_60_characters(self) -> None:
        messages = main.read_messages(self.data_dir)

        self.assertTrue(all(40 <= len(message) <= 60 for message in messages))

    def test_saves_birthdate_and_derived_zodiac(self) -> None:
        zodiac = main.save_birthdate(self.data_dir, 4, 20)

        settings = json.loads((self.data_dir / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(zodiac, "牡牛座")
        self.assertEqual(
            settings,
            {"birth_month": 4, "birth_day": 20, "zodiac": "牡牛座"},
        )

    def test_rejects_invalid_birthdate_when_saving(self) -> None:
        with self.assertRaisesRegex(ValueError, main.INVALID_BIRTHDATE_MESSAGE):
            main.save_birthdate(self.data_dir, 2, 30)

    def test_history_display_order_is_ascending_without_mutating_records(self) -> None:
        records = [
            {"date": "2026-12-14", "zodiac": "牡羊座", "message": "新しい"},
            {"date": "2026-12-12", "zodiac": "牡牛座", "message": "古い"},
        ]

        display_records = main.history_in_chronological_order(records)

        self.assertEqual(
            [record["date"] for record in display_records],
            ["2026-12-12", "2026-12-14"],
        )
        self.assertEqual(records[0]["date"], "2026-12-14")


if __name__ == "__main__":
    unittest.main()
