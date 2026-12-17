import copy
import unittest

from streetscape import refit_activity_court


class ActivityCourtTests(unittest.TestCase):
    def test_refit_only_clears_conflicts_and_reseats_the_lamp_once(self):
        seat = [223.5, 49, 3.26176, 2.583]
        layout = {
            'trees': [
                [335, 36],  # east entrance
                [345.4, 31],  # east drive
                [236.5, 86],  # west drive
                [359, 56],  # east parking row
                [350, 68],  # west parking row
                [301, 36],
                [-175, 36],
            ],
            'lamps': [[223.5, 49, 3.24147, 2.583], [344.5, 45], [432, 6]],
            'beds': [[340, 47], [303, 32]],
            'cycles': [[345.4, 31]],
        }
        original = copy.deepcopy(layout)
        result = refit_activity_court(layout, [seat])
        self.assertEqual(result['trees'], [[301, 36], [-175, 36]])
        self.assertEqual(result['lamps'], [seat, [432, 6]])
        self.assertEqual(result['beds'], [[303, 32]])
        self.assertEqual(result['cycles'], original['cycles'])
        self.assertEqual(refit_activity_court(result, [seat]), result)
        self.assertEqual(layout, original)

    def test_incomplete_or_ambiguous_seats_cannot_overwrite_layout(self):
        seat = [223.5, 49, 3.26176, 2.583]
        layout = {'trees': [], 'lamps': [seat], 'beds': []}
        for posts in ([], [seat, seat], [seat, [225, 47, 3.25, 2.583]]):
            with self.subTest(posts=posts), self.assertRaises(ValueError):
                refit_activity_court(layout, posts)
