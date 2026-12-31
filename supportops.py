#!/usr/bin/env python3
"""SupportOps Dashboard.

Reads IT support tickets from a CSV file and generates an HTML dashboard
with operational metrics: ticket volume, SLA compliance, resolution time,
and breakdowns by category, priority, and status.

Only the Python standard library is required.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Iterable


REQUIRED_COLUMNS = {
    "ticket_id",
    "created_at",
    "resolved_at",
    "category",
    "priority",
    "status",
    "sla_hours",
}


RESOLVED_STATUSES = {"resolved", "closed", "done"}


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    created_at: datetime
    resolved_at: datetime | None
    category: str
    priority: str
    status: str
    sla_hours: float

    @property
    def is_resolved(self) -> bool:
        return self.resolved_at is not None and self.status.lower() in RESOLVED_STATUSES

    def is_overdue(self, as_of: datetime) -> bool:
        """True for an unfinished ticket already past its SLA target at ``as_of``."""
        if self.resolved_at is not None or self.status.lower() in RESOLVED_STATUSES:
            return False
        return (as_of - self.created_at).total_seconds() / 3600 > self.sla_hours

    @property
    def resolution_hours(self) -> float | None:
        if self.resolved_at is None:
            return None
        return (self.resolved_at - self.created_at).total_seconds() / 3600

    @property
    def met_sla(self) -> bool | None:
        hours = self.resolution_hours
        if hours is None:
            return None
        return hours <= self.sla_hours


def parse_datetime(value: str) -> datetime:
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported date format: {value!r}")


def load_tickets(path: Path) -> list[Ticket]:
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

        tickets: list[Ticket] = []
        for row in reader:
            try:
                tickets.append(parse_row(row))
            except ValueError as error:
                raise ValueError(f"Line {reader.line_num}: {error}") from error
    return tickets


def parse_row(row: dict[str, str | None]) -> Ticket:
    values = {column: (row.get(column) or "").strip() for column in REQUIRED_COLUMNS}
    created_at = parse_datetime(values["created_at"])
    resolved_at = (
        parse_datetime(values["resolved_at"]) if values["resolved_at"] else None
    )
    if resolved_at is not None and resolved_at < created_at:
        raise ValueError("resolved_at is earlier than created_at")
    try:
        sla_hours = float(values["sla_hours"])
    except ValueError:
        raise ValueError(
            f"sla_hours must be a number, got {values['sla_hours']!r}"
        ) from None
    return Ticket(
        ticket_id=values["ticket_id"],
        created_at=created_at,
        resolved_at=resolved_at,
        category=values["category"],
        priority=values["priority"],
        status=values["status"],
        sla_hours=sla_hours,
    )


def percentage(part: int, total: int) -> float | None:
    return round((part / total) * 100, 1) if total else None


def summarize(tickets: Iterable[Ticket], as_of: datetime | None = None) -> dict:
    tickets = list(tickets)
    as_of = as_of or datetime.now()
    resolved = [ticket for ticket in tickets if ticket.is_resolved]
    open_tickets = [ticket for ticket in tickets if not ticket.is_resolved]
    sla_results = [ticket.met_sla for ticket in resolved if ticket.met_sla is not None]
    resolution_times = [
        ticket.resolution_hours
        for ticket in resolved
        if ticket.resolution_hours is not None
    ]

    return {
        "total_tickets": len(tickets),
        "resolved_tickets": len(resolved),
        "open_tickets": len(open_tickets),
        "resolution_rate_percent": percentage(len(resolved), len(tickets)),
        "sla_compliance_percent": percentage(sum(sla_results), len(sla_results)),
        "average_resolution_hours": round(mean(resolution_times), 2)
        if resolution_times
        else None,
        "by_category": dict(Counter(ticket.category for ticket in tickets).most_common()),
        "by_priority": dict(Counter(ticket.priority for ticket in tickets).most_common()),
        "by_status": dict(Counter(ticket.status for ticket in tickets).most_common()),
        "sla_breaches": [
            ticket.ticket_id for ticket in resolved if ticket.met_sla is False
        ],
        "open_sla_breaches": [
            ticket.ticket_id for ticket in tickets if ticket.is_overdue(as_of)
        ],
    }


def bar_rows(data: dict[str, int]) -> str:
    if not data:
        return "<p>No data available.</p>"
    maximum = max(data.values())
    rows = []
    for label, value in data.items():
        width = round((value / maximum) * 100) if maximum else 0
        rows.append(
            '<div class="bar-row">'
            f'<span class="bar-label">{html.escape(label)}</span>'
            f'<span class="bar-track"><span class="bar" style="width:{width}%"></span></span>'
            f'<strong>{value}</strong>'
            "</div>"
        )
    return "\n".join(rows)


def percent_text(value: float | None) -> str:
    return f"{value}%" if value is not None else "—"


def render_html(summary: dict) -> str:
    breaches = summary["sla_breaches"]
    breach_text = ", ".join(breaches) if breaches else "None"
    open_breaches = summary["open_sla_breaches"]
    open_breach_text = ", ".join(open_breaches) if open_breaches else "None"
    average = summary["average_resolution_hours"]
    average_text = f"{average}h" if average is not None else "—"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SupportOps Dashboard</title>
<style>
  body {{ font-family: Inter, Arial, sans-serif; margin: 0; background: #0f172a; color: #e2e8f0; }}
  main {{ max-width: 1080px; margin: 0 auto; padding: 40px 20px; }}
  h1 {{ margin-bottom: 8px; }}
  .subtitle {{ color: #94a3b8; margin-top: 0; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin: 28px 0; }}
  .card, section {{ background: #1e293b; border: 1px solid #334155; border-radius: 16px; padding: 20px; }}
  .metric {{ font-size: 2rem; font-weight: 800; color: #38bdf8; }}
  .label {{ color: #94a3b8; }}
  section {{ margin-top: 16px; }}
  .bar-row {{ display: grid; grid-template-columns: 150px 1fr 40px; gap: 12px; align-items: center; margin: 10px 0; }}
  .bar-track {{ background: #334155; border-radius: 999px; height: 12px; overflow: hidden; }}
  .bar {{ display: block; height: 100%; background: #38bdf8; border-radius: 999px; }}
  footer {{ color: #64748b; margin-top: 28px; font-size: .9rem; }}
</style>
</head>
<body>
<main>
  <h1>SupportOps Dashboard</h1>
  <p class="subtitle">IT support operations at a glance: volume, SLA, and resolution performance.</p>

  <div class="grid">
    <div class="card"><div class="metric">{summary['total_tickets']}</div><div class="label">Total tickets</div></div>
    <div class="card"><div class="metric">{summary['resolved_tickets']}</div><div class="label">Resolved</div></div>
    <div class="card"><div class="metric">{summary['open_tickets']}</div><div class="label">Still open</div></div>
    <div class="card"><div class="metric">{percent_text(summary['sla_compliance_percent'])}</div><div class="label">SLA compliance</div></div>
    <div class="card"><div class="metric">{average_text}</div><div class="label">Avg. resolution time</div></div>
    <div class="card"><div class="metric">{percent_text(summary['resolution_rate_percent'])}</div><div class="label">Resolution rate</div></div>
  </div>

  <section><h2>Tickets by category</h2>{bar_rows(summary['by_category'])}</section>
  <section><h2>Tickets by priority</h2>{bar_rows(summary['by_priority'])}</section>
  <section><h2>Tickets by status</h2>{bar_rows(summary['by_status'])}</section>
  <section><h2>SLA breaches (resolved)</h2><p>{html.escape(breach_text)}</p></section>
  <section><h2>Open tickets past SLA</h2><p>{html.escape(open_breach_text)}</p></section>

  <footer>Generated by SupportOps Dashboard. Sample data is synthetic and for demonstration only.</footer>
</main>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an IT support operations dashboard from a CSV file.")
    parser.add_argument("input", type=Path, help="CSV file with support tickets")
    parser.add_argument("--html", type=Path, default=Path("report.html"), help="Output HTML report")
    parser.add_argument("--json", type=Path, default=Path("summary.json"), help="Output JSON summary")
    parser.add_argument(
        "--as-of",
        type=parse_datetime,
        help="Reference time for open tickets, e.g. '2026-01-20 18:00' (default: now)",
    )
    args = parser.parse_args()

    try:
        tickets = load_tickets(args.input)
    except ValueError as error:
        parser.error(str(error))
    summary = summarize(tickets, args.as_of)

    args.html.write_text(render_html(summary), encoding="utf-8")
    args.json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Processed {summary['total_tickets']} tickets.")
    print(f"HTML report: {args.html}")
    print(f"JSON summary: {args.json}")


if __name__ == "__main__":
    main()
