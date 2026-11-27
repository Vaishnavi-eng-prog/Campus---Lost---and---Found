import unittest
from campus_lost_found import calculate_score, classify, find_matches, search_items, summary, validate_record

LOST = {"id":"L001","type":"lost","name":"Blue Water Bottle","category":"Water Bottle","color":"Blue","location":"Library","date":"2026-11-20","status":"open"}
FOUND = {"id":"F001","type":"found","name":"Blue Steel Water Bottle","category":"Water Bottle","color":"Blue","location":"Library","date":"2026-11-21","status":"open"}

class CampusLostFoundTests(unittest.TestCase):
    def test_strong_match_scores_100(self):
        score, _ = calculate_score(LOST, FOUND)
        self.assertEqual(score, 100)
        self.assertEqual(classify(score), "Strong")
    def test_thresholds(self):
        self.assertEqual(classify(49), "Weak")
        self.assertEqual(classify(50), "Possible")
        self.assertEqual(classify(79), "Possible")
        self.assertEqual(classify(80), "Strong")
    def test_invalid_date_is_rejected(self):
        broken = dict(LOST, date="20-11-2026")
        with self.assertRaises(ValueError): validate_record(broken)
    def test_search_and_summary(self):
        items = [LOST, FOUND]
        self.assertEqual(len(search_items(items, "library")), 2)
        self.assertEqual(summary(items)["total"], 2)
        self.assertEqual(find_matches(items)[0]["score"], 100)

if __name__ == "__main__": unittest.main()
