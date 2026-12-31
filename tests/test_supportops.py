import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from supportops import Ticket, load_tickets, render_html, summarize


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

    def test_open_ticket_past_sla(self):
        ticket = Ticket("INC-1", datetime(2026, 1, 1, 9), None, "A", "High", "Open", 8)

        late = summarize([ticket], as_of=datetime(2026, 1, 1, 18))
        on_time = summarize([ticket], as_of=datetime(2026, 1, 1, 17))

        self.assertEqual(late["open_sla_breaches"], ["INC-1"])
        self.assertEqual(on_time["open_sla_breaches"], [])

    def test_no_resolved_tickets_has_no_compliance(self):
        self.assertIsNone(summarize([])["sla_compliance_percent"])
        self.assertIn("—", render_html(summarize([])))

    def test_invalid_rows_report_line(self):
        cases = {
            "2026-01-05 10:00,2026-01-05 09:00,A,High,Resolved,8": "earlier than",
            "2026-01-05 10:00,,A,High,Open,": "sla_hours",
            "05/01/2026 10:00,,A,High,Open,8": "Unsupported date",
        }
        header = "ticket_id,created_at,resolved_at,category,priority,status,sla_hours"
        for row, message in cases.items():
            with self.subTest(row=row), TemporaryDirectory() as folder:
                path = Path(folder) / "tickets.csv"
                path.write_text(f"{header}\nINC-1,{row}\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, f"Line 2: .*{message}"):
                    load_tickets(path)


if __name__ == "__main__":
    unittest.main()
