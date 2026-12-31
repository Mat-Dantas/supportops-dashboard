import unittest
from datetime import datetime
from pathlib import Path

from supportops import Ticket, load_tickets, summarize


class SupportOpsTests(unittest.TestCase):
    def test_summary_metrics(self):
        tickets = [
            Ticket(
                ticket_id="INC-1",
                created_at=datetime(2026, 1, 1, 9, 0),
                resolved_at=datetime(2026, 1, 1, 11, 0),
                category="Access",
                priority="High",
                status="Resolved",
                sla_hours=8,
            ),
            Ticket(
                ticket_id="INC-2",
                created_at=datetime(2026, 1, 1, 9, 0),
                resolved_at=datetime(2026, 1, 3, 9, 0),
                category="Network",
                priority="Critical",
                status="Resolved",
                sla_hours=4,
            ),
            Ticket(
                ticket_id="INC-3",
                created_at=datetime(2026, 1, 2, 9, 0),
                resolved_at=None,
                category="Access",
                priority="Low",
                status="Open",
                sla_hours=48,
            ),
        ]

        summary = summarize(tickets)

        self.assertEqual(summary["total_tickets"], 3)
        self.assertEqual(summary["resolved_tickets"], 2)
        self.assertEqual(summary["open_tickets"], 1)
        self.assertEqual(summary["sla_compliance_percent"], 50.0)
        self.assertEqual(summary["sla_breaches"], ["INC-2"])
        self.assertEqual(summary["by_category"]["Access"], 2)

    def test_load_sample_tickets(self):
        path = Path(__file__).parents[1] / "data" / "sample_tickets.csv"
        tickets = load_tickets(path)
        self.assertEqual(len(tickets), 24)
        self.assertEqual(tickets[0].ticket_id, "INC-1001")


if __name__ == "__main__":
    unittest.main()
