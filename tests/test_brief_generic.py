import unittest

import agent


def parse(desc, controls):
    return agent.parse_brief({"description": desc, "controls": controls})


class RealBriefsUnchanged(unittest.TestCase):
    """The generic additions must never alter what the specialist skills read."""

    def test_specialists_keep_old_fields_and_ignore_generic_ones(self):
        b = parse("", "Press any key to begin. Use arrow keys in a dungeon. Press R to restart.")
        self.assertEqual((b.opener, b.restart), ("Space", "r"))
        self.assertEqual((b.restart_key, b.move_keys), ("", ()))


class GenericBriefs(unittest.TestCase):
    def check(self, controls, opener, restart, tap, move, desc="A game."):
        b = parse(desc, controls)
        self.assertEqual(b.mode, "explore")
        self.assertEqual((b.opener, b.restart_key, b.tap, b.move_keys), (opener, restart, tap, move))

    def test_launch_key_and_again(self):
        self.check("Press Space to launch the ball, and again after the game ends. Use the left and right arrow keys to move the paddle.",
                   "Space", "Space", "", ("ArrowLeft", "ArrowRight"))

    def test_serve_and_restart_same_key(self):
        self.check("Press Space to serve, and again to restart. Move your paddle up and down with W and S.",
                   "Space", "Space", "", ("w", "s"))

    def test_multi_verb_sentence(self):
        self.check("Press Space to start, to jump, and to try again after a crash.", "Space", "Space", "Space", ())

    def test_wasd_and_no_opener(self):
        self.check("Move one tile per key press with WASD. Walls block you.", "", "", "", ("a", "d", "w", "s"))

    def test_arrows_or_wasd_prefers_arrows_and_reads_restart(self):
        self.check("Move freely with the arrow keys or WASD. Press R to restart after your last heart is gone.",
                   "", "r", "", ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"))

    def test_start_or_restart_enter(self):
        self.check("Press Enter to start or restart. The left and right arrow keys slide your ship; hold Space to fire.",
                   "Enter", "Enter", "Space", ("ArrowLeft", "ArrowRight"))

    def test_press_key_after_clause_then_try_again(self):
        self.check("Run around with WASD. Press R after your last life to try again.", "", "r", "", ("a", "d", "w", "s"))

    def test_an_article_a_is_not_a_key(self):
        b = parse("", "Click a block to select it. Use a mouse.")
        self.assertEqual(b.move_keys, ())


if __name__ == "__main__":
    unittest.main()
