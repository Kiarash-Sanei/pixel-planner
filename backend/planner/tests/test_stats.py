import datetime
import json
import random
import shutil
import subprocess
import unittest
from pathlib import Path

from ..services import moods, stats
from .base import ApiTest

SITE = Path(__file__).resolve().parents[3] / "frontend/src"
# Runs the site's own code, compiled by the Next.js compiler, with its imports resolved by hand.
SCRIPT = """
const fs = require('fs');
const {root, entries, year, today, minutes} = JSON.parse(fs.readFileSync(0));
(async () => {
  const swc = require(root + '/../node_modules/next/dist/build/swc');
  await swc.loadBindings();
  const load = (file, given) => {
    const source = fs.readFileSync(root + file, 'utf8');
    const {code} = swc.transformSync(source, {jsc: {parser: {syntax: 'typescript'}, target: 'es2022'}, module: {type: 'commonjs'}});
    const exports = {};
    new Function('exports', 'require', code)(exports, () => given);
    return exports;
  };
  const {streak, yearStats} = load('/features/moods/entries.ts', load('/shared/lib/dates.ts', {}));
  const {inHours} = load('/features/planner/events.ts', {});
  console.log(JSON.stringify({...yearStats(entries, year), streak: streak(entries, today), hours: minutes.map(inHours)}));
})();
"""


class StatsTest(ApiTest):
    @unittest.skipUnless(shutil.which("node") and (SITE.parent / "node_modules/next").exists(), "needs Node and the site's packages")
    def test_same_numbers_as_the_site(self):
        pick = random.Random(7)
        first = datetime.date(2026, 1, 1)
        for chance in (0.3, 0.97):
            days = {(first + datetime.timedelta(days=i)).isoformat():
                    {"mood": pick.randint(1, 5), "tags": pick.sample(["work", "Work", "gym", "rest"], 2), "note": ""}
                    for i in range(365) if pick.random() < chance}
            moods.save_days(self.user, days, replace=True)
            minutes = list(range(0, 400, 7))
            asked = {"root": str(SITE), "entries": days, "year": 2026, "today": "2026-12-31", "minutes": minutes}
            run = subprocess.run(["node", "--no-warnings", "-e", SCRIPT], input=json.dumps(asked), capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            site = json.loads(run.stdout)
            ours = stats.moods_between(self.user, first, datetime.date(2027, 1, 1))
            self.assertEqual({str(k): v for k, v in ours["counts"].items()}, site["counts"])
            self.assertEqual((ours["logged"], f"{ours['average']:.1f}", ours["top_tag"]),
                             (site["logged"], site["average"], site["topTag"]))
            self.assertEqual(stats.streak(self.user, datetime.date(2026, 12, 31)), site["streak"])
            self.assertEqual([f"{stats.in_hours(m):g}" for m in minutes], site["hours"])

    def test_hours_of_a_day(self):
        self.make(starts_at="2026-12-28T23:00", ends_at="2026-12-29T01:30")
        done = self.make(kind="fun")[1]
        self.call("put", f"events/{done['id']}/done/?occurrence=2026-12-28", {"done": True})
        found = self.call("get", "events/?from=2026-12-28&to=2026-12-29")[1]["events"]
        self.assertEqual(stats.day_hours(found, datetime.date(2026, 12, 28)),
                         {"serious": {"done": 0, "planned": 1.0}, "fun": {"done": 0.5, "planned": 0.5}})
        self.assertEqual(stats.total_hours(self.user, datetime.date(2020, 1, 1), datetime.date(2027, 1, 1)), {"serious": 0, "fun": 0.5})
