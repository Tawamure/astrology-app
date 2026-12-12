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
        (self.data_dir / "settings.json").write_text(
            json.dumps({"zodiac": "牡羊座"}, ensure_ascii=False),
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

    def test_prompts_and_saves_zodiac_when_settings_are_missing(self) -> None:
        (self.data_dir / "settings.json").unlink()
        result = main.run(self.data_dir, date(2026, 12, 12), lambda _prompt: "2")

        self.assertTrue(result.startswith("2026-12-12 牡牛座: "))
        settings = json.loads((self.data_dir / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings, {"zodiac": "牡牛座"})

    def test_prompts_when_zodiac_is_unset(self) -> None:
        (self.data_dir / "settings.json").write_text("{}", encoding="utf-8")
        result = main.run(self.data_dir, date(2026, 12, 12), lambda _prompt: "魚座")

        self.assertTrue(result.startswith("2026-12-12 魚座: "))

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


if __name__ == "__main__":
    unittest.main()
