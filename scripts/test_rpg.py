import unittest
from datetime import date
from xml.etree import ElementTree as ET
import rpg


class RPGTests(unittest.TestCase):
    def test_boundaries(self):
        for merged, rank in [(0,'D'), (99,'A'), (100,'S'), (200,'S+'), (1000,'LEGENDARY')]:
            s = dict(merged=merged, commits=0, prs=merged, repos=0, contribs=0, days=[0]*365)
            self.assertIn('aria-label="RANK '+rank+'"', rpg.profile(s))
            ET.fromstring(rpg.analytics(s, [], []))

    def test_language_filter(self):
        repos = [dict(language='Python',private=True,fork=False),
                 dict(language='HTML',private=False,fork=True),
                 dict(language='CSS',private=False,fork=False)]
        card = rpg.analytics(dict(merged=5,days=[0]*365),repos,[])
        self.assertIn('CSS',card)
        self.assertNotIn('PYTHON',card)
        self.assertNotIn('HTML',card)

    def test_india_midnight(self):
        events = [dict(type='PushEvent',created_at='2026-12-31T18:31:00Z')]
        self.assertIn('TODAY',rpg.footer(events,date(2027,1,1)))
        ET.fromstring(rpg.journal(events,[],date(2027,1,1)))

    def test_snake_eats_each_active_day_once(self):
        for days in ([0]*365, [1]*365, [i % 5 for i in range(365)]):
            seen = set()
            length = 3
            previous = (-1, 6)
            for body in rpg.snake_frames(days):
                x, y = body[-1]
                self.assertEqual(abs(x-previous[0]) + abs(y-previous[1]), 1)
                previous = (x, y)
                seen.add(7*x+y)
                length += bool(days[7*x+y])
                self.assertEqual(len(body), length)
                self.assertEqual(len(set(body)), length)
            self.assertEqual(seen, set(range(365)))

    def test_snake_animation_loop(self):
        root = ET.fromstring(rpg.snake_map([1]*365, ['empty', 'food']))
        self.assertEqual(len(root.findall('rect')), 365)
        for anim in root.iter('animate'):
            self.assertEqual(anim.get('values'), 'food;#ffbf40;empty')
            self.assertEqual(anim.get('repeatCount'), 'indefinite')
            start, enter, leave = map(float, anim.get('keyTimes').split(';'))
            self.assertTrue(start == 0 < enter < leave < 1)
