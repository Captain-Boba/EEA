import sqlite3
import unittest

from electricity_atlas.db import initialize
from electricity_atlas.ember_aggregation import aggregate_ember_country
from electricity_atlas.eurostat_importer import retain_uk_gdp, uk_gdp_baseline
from electricity_atlas.localization import localize_payload
from electricity_atlas.refresh_safety import observation_coverage, require_preserved_coverage
from electricity_atlas.timeseries import build_timeseries


class EurostatRetentionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        initialize(self.db)
        for year in range(2015, 2020):
            for country in ("UK", "DE"):
                self.seed(country, year)

    def seed(self, country, year):
        self.db.executemany("""INSERT INTO period_observation VALUES
            (?,?,?,'yearly','eurostat',?,'',?,?,?,'observed')""", [
            (country, f"{year}-01-01", f"{year}-12-31", "eurostat/nama_10_gdp",
             "gdp_current_billion_eur", 2500.5, "billion EUR"),
            (country, f"{year}-01-01", f"{year}-12-31", "eurostat/nama_10_pc",
             "gdp_per_capita_pps", 31234, "PPS/person")])

    def test_repeated_loss_and_independent_recovery(self):
        coverage = observation_coverage(self.db)
        for _ in range(2):
            before = uk_gdp_baseline(self.db)
            self.db.execute("DELETE FROM period_observation WHERE country_code='UK'")
            with self.assertRaisesRegex(ValueError, "10 published"):
                require_preserved_coverage(self.db, coverage)
            self.assertEqual(len(retain_uk_gdp(self.db, before)), 10)
            require_preserved_coverage(self.db, coverage)
        row = aggregate_ember_country(self.db, "UK", 2019)
        self.assertEqual(row["retained_source_periods"], ["2019"])
        self.assertEqual(row["gdp_current_billion_eur"], 2500.5)
        self.assertEqual(row["gdp_per_capita_pps"], 31234)
        self.assertIn("consumption_gdp_intensity_kwh_eur", row["retained_source_metrics"])
        self.assertNotIn("generation_twh", row["retained_source_metrics"])
        self.assertIn("BIP", localize_payload(row, "de")["quality_issues"][-1]["details"])
        series = build_timeseries(self.db, "gdp_current_billion_eur", ["UK"], "2015", "2019")
        self.assertEqual([p["quality_status"] for p in series["countries"][0]["values"]],
                         ["retained_source_gap"] * 5)
        before = uk_gdp_baseline(self.db)
        self.db.execute("DELETE FROM period_observation WHERE country_code='UK'")
        self.seed("UK", 2019)
        self.db.execute("UPDATE period_observation SET value=2400 WHERE country_code='UK'")
        self.db.execute("DELETE FROM period_observation WHERE country_code='UK' AND metric='gdp_per_capita_pps'")
        self.assertEqual(len(retain_uk_gdp(self.db, before)), 9)
        row = aggregate_ember_country(self.db, "UK", 2019)
        self.assertEqual(row["gdp_current_billion_eur"], 2400)
        self.assertEqual(row["retained_source_metrics"], ["gdp_per_capita_pps"])

    def test_other_losses_still_block(self):
        self.seed("UK", 2020)
        self.seed("DE", 2020)
        for predicate in ("country_code='DE'", "period_start='2020-01-01'",
                          "metric='gdp_current_billion_eur'", "1=1"):
            with self.subTest(predicate=predicate):
                self.db.execute("SAVEPOINT scenario")
                coverage = observation_coverage(self.db)
                before = uk_gdp_baseline(self.db)
                self.db.execute("DELETE FROM period_observation WHERE " + predicate)
                self.assertFalse(retain_uk_gdp(self.db, before))
                with self.assertRaises(ValueError):
                    require_preserved_coverage(self.db, coverage)
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")

    def test_no_invented_values_or_changed_units(self):
        self.db.execute("DELETE FROM period_observation WHERE country_code='UK'")
        self.assertFalse(retain_uk_gdp(self.db, uk_gdp_baseline(self.db)))
        self.seed("UK", 2019)
        before = uk_gdp_baseline(self.db)
        coverage = observation_coverage(self.db)
        self.db.execute("UPDATE period_observation SET unit='other' WHERE country_code='UK'")
        self.assertFalse(retain_uk_gdp(self.db, before))
        with self.assertRaises(ValueError):
            require_preserved_coverage(self.db, coverage)
