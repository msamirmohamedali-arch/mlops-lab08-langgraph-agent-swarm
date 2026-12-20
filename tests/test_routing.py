import unittest

from src.routing import MAX_DEVELOPER_ATTEMPTS, choose_next_step


class SupervisorRoutingTests(unittest.TestCase):
    def test_empty_state_starts_with_developer(self):
        self.assertEqual(choose_next_step({"current_code": "", "revision_count": 0}), "Developer")

    def test_new_draft_routes_to_qa(self):
        state = {"current_code": "def answer(): pass", "review_status": "pending", "revision_count": 1}
        self.assertEqual(choose_next_step(state), "QA_Engineer")

    def test_approved_code_finishes(self):
        state = {"current_code": "valid", "review_status": "approved", "revision_count": 1}
        self.assertEqual(choose_next_step(state), "FINISH")

    def test_rejected_code_loops_to_developer_while_attempts_remain(self):
        state = {"current_code": "valid", "review_status": "rejected", "revision_count": 1}
        self.assertEqual(choose_next_step(state), "Developer")

    def test_attempt_limit_stops_instead_of_looping_forever(self):
        state = {
            "current_code": "valid",
            "review_status": "rejected",
            "revision_count": MAX_DEVELOPER_ATTEMPTS,
        }
        self.assertEqual(choose_next_step(state), "FINISH")


if __name__ == "__main__":
    unittest.main()
