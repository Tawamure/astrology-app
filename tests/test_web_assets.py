import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
PAGES_DIR = PROJECT_DIR / "docs"


class WebAssetTests(unittest.TestCase):
    def test_pages_contains_only_app_and_approved_public_data(self) -> None:
        published_files = {
            path.relative_to(PAGES_DIR).as_posix()
            for path in PAGES_DIR.rglob("*")
            if path.is_file()
        }

        self.assertEqual(
            published_files,
            {
                "app.js",
                "index.html",
                "styles.css",
                "data/messages.txt",
                "data/zodiac_ranges.json",
            },
        )

    def test_pages_public_data_matches_desktop_sources(self) -> None:
        for filename in ("messages.txt", "zodiac_ranges.json"):
            with self.subTest(filename=filename):
                self.assertEqual(
                    (PAGES_DIR / "data" / filename).read_bytes(),
                    (PROJECT_DIR / "data" / filename).read_bytes(),
                )


if __name__ == "__main__":
    unittest.main()
