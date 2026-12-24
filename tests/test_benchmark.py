import unittest

from playlist import benchmark


class RemovalTest(unittest.TestCase):
    def test_it_reports_both_structures_for_the_same_size(self):
        row = benchmark.measure_removal(1000, 20)
        self.assertEqual(row["size"], 1000)
        self.assertGreater(row["list_us"], 0)
        self.assertGreater(row["linked_us"], 0)

    def test_both_numbers_are_microseconds_not_seconds(self):
        row = benchmark.measure_removal(1000, 50)
        self.assertLess(row["list_us"], 10000)

    def test_a_size_below_three_is_refused(self):
        with self.assertRaises(ValueError):
            benchmark.measure_removal(2)

    def test_no_repeats_is_refused(self):
        with self.assertRaises(ValueError):
            benchmark.measure_removal(1000, 0)

    def test_a_long_list_pays_more_than_a_short_one(self):
        short = benchmark.measure_removal(1000, 200)
        long = benchmark.measure_removal(200000, 200)
        self.assertGreater(long["list_us"], short["list_us"])


class LookupTest(unittest.TestCase):
    def test_it_reports_both_ways_of_finding_an_id(self):
        row = benchmark.measure_lookup(1000, 20)
        self.assertEqual(row["size"], 1000)
        self.assertGreater(row["list_us"], 0)
        self.assertGreater(row["dict_us"], 0)

    def test_scanning_a_list_is_slower_than_a_dict(self):
        row = benchmark.measure_lookup(50000, 20)
        self.assertGreater(row["ratio"], 1)

    def test_a_tiny_size_is_refused(self):
        with self.assertRaises(ValueError):
            benchmark.measure_lookup(2)


class RunTest(unittest.TestCase):
    def test_run_measures_every_size_it_was_given(self):
        result = benchmark.run(sizes=(1000, 2000), repeats=10)
        self.assertEqual([row["size"] for row in result["removal"]], [1000, 2000])
        self.assertEqual([row["size"] for row in result["lookup"]], [1000, 2000])


if __name__ == "__main__":
    unittest.main()
