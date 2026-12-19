import json
import tempfile
import unittest
from pathlib import Path

from qa.run_pair import full_episode


class EnduranceGateTest(unittest.TestCase):
    def test_nominal_length_and_ok_alone_cannot_complete_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "episode.json"
            self.assertFalse(full_episode(path, "blarglike", 10))
            good = {"game": "blarglike", "minutes": 10, "status": "ok", "elapsed_s": 600}
            for changes in ({"elapsed_s": 599.8}, {"wall_capped_s": 600},
                            {"render_stats": {"wall_capped_s": 310.2}}, {"game": "off_line"},
                            {"status": "interrupted"}, {"minutes": 9}):
                path.write_text(json.dumps({**good, **changes}))
                self.assertFalse(full_episode(path, "blarglike", 10), changes)
            path.write_text(json.dumps(good))
            self.assertTrue(full_episode(path, "blarglike", 10))
