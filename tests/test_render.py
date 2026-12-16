import importlib.util
import tempfile
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'profile'))
import animations
from PIL import Image

spec = importlib.util.spec_from_file_location('render', Path(__file__).resolve().parents[1] / 'profile/render.py')
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)

class DashboardTests(unittest.TestCase):
    def test_streaks_and_weekly_data_are_window_bounded(self):
        days = [{'date': f'2026-01-0{i}', 'contributionCount': n} for i, n in enumerate([1, 1, 0, 2, 0], 1)]
        user = {'contributionsCollection': {'contributionCalendar': {'totalContributions': 4, 'weeks': [{'contributionDays': days}]}}}
        old = render.OUT
        with tempfile.TemporaryDirectory() as directory:
            try:
                render.OUT = Path(directory)
                render.write_contribution_dashboard(user)
                render.write_activity_chart(user)
                dashboard = (render.OUT / 'contribution-dashboard.svg').read_text()
                self.assertIn('2 days', dashboard)
                self.assertIn('1 day', dashboard)
                self.assertIn('2026-01-04', dashboard)
                self.assertIn('2026-01-01 – 2026-01-02', dashboard)
                self.assertIn('WEEKLY TOTALS', (render.OUT / 'contribution-activity.svg').read_text())
            finally:
                render.OUT = old

    def test_snake_uses_each_actual_day_and_color(self):
        days = [
            {'date': '2026-01-01', 'contributionCount': 0, 'contributionLevel': 'NONE'},
            {'date': '2026-01-02', 'contributionCount': 3, 'contributionLevel': 'FOURTH_QUARTILE'},
        ]
        user = {'contributionsCollection': {'contributionCalendar': {'weeks': [{'contributionDays': days}]}}}
        old = render.OUT
        with tempfile.TemporaryDirectory() as directory:
            try:
                render.OUT = Path(directory)
                render.write_snake(user)
                data = (render.OUT / 'contribution-snake.svg').read_text()
                self.assertIn('2026-01-01: 0 contributions', data)
                self.assertIn('2026-01-02: 3 contributions', data)
                self.assertIn(render.PALETTE[4], data)
                self.assertIn('<animateMotion', data)
            finally:
                render.OUT = old

    def test_avatar_preserves_embedded_image_offline(self):
        old = render.OUT
        with tempfile.TemporaryDirectory() as directory:
            try:
                render.OUT = Path(directory)
                (render.OUT / 'hero.svg').write_text('<svg><image href="data:image/png;base64,YWJj"/></svg>')
                self.assertEqual(render.avatar_data(), 'data:image/png;base64,YWJj')
            finally:
                render.OUT = old

    def test_animated_gifs_use_the_calendar_and_contain_frames(self):
        days = [{'date': '2026-01-01', 'contributionCount': 0, 'contributionLevel': 'NONE'},
                {'date': '2026-01-02', 'contributionCount': 2, 'contributionLevel': 'FOURTH_QUARTILE'}]
        user = {'contributionsCollection': {'contributionCalendar': {'weeks': [{'contributionDays': days}]}}}
        entries = animations.calendar(user)
        self.assertEqual([entry[0] for entry in entries], days)
        self.assertEqual(entries[0][1:], (0, 4))  # Thursday in a Sunday-first grid
        with tempfile.TemporaryDirectory() as directory:
            animations.write_contribution_gifs(user, Path(directory))
            for name in ('contribution-snake.gif', 'contribution-tetris.gif'):
                with Image.open(Path(directory) / name) as image:
                    self.assertEqual(image.format, 'GIF')
                    self.assertGreater(image.n_frames, 1)
                    self.assertEqual(image.info['loop'], 0)

    def test_profile_readme_uses_real_avatar_and_animated_contributions(self):
        root = Path(__file__).resolve().parents[1]
        readme = (root / 'README.md').read_text(encoding='utf-8')
        self.assertIn('src="https://github.com/vishalmoota.png"', readme)
        self.assertIn('src="profile-assets/contribution-snake.gif"', readme)
        self.assertIn('src="profile-assets/contribution-tetris.gif"', readme)
        self.assertNotIn('Static block visualization', readme)
        self.assertNotIn('External image cannot be fetched', readme)

    def test_hero_has_no_initials_substitute(self):
        root = Path(__file__).resolve().parents[1]
        self.assertNotIn('>VM</text>', (root / 'profile-assets/hero.svg').read_text(encoding='utf-8'))

if __name__ == '__main__':
    unittest.main()
