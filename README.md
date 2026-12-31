# SupportOps Dashboard

A small Python tool that turns IT support ticket data into an operational dashboard. It was built to connect three areas of my background: IT support, systems, and product thinking.

Given a CSV export of support tickets, the tool calculates ticket volume, resolution rate, SLA compliance, average resolution time, and breakdowns by category, priority, and status. It then generates a self-contained HTML report and a JSON summary.

## Why this project

Support teams often export ticket data but still need a fast way to answer operational questions:

- How many tickets are still open?
- Are we meeting our SLAs?
- Which categories generate the most demand?
- How long does resolution take on average?
- Which tickets breached their SLA?

SupportOps Dashboard answers those questions with no external dependencies.

## Features

- CSV input with validation of required columns
- SLA compliance and breach detection
- Average resolution time
- Breakdowns by category, priority, and status
- Responsive HTML dashboard generated from the data
- Machine-readable JSON summary
- Unit tests
- Synthetic sample dataset included

## Tech stack

- Python 3.10+
- Standard library only: `csv`, `argparse`, `dataclasses`, `statistics`, `json`, and `html`

## Quick start

```bash
git clone https://github.com/Mat-Dantas/supportops-dashboard.git
cd supportops-dashboard
python3 supportops.py data/sample_tickets.csv --html report.html --json summary.json --as-of "2026-01-20 18:00"
```

Open `report.html` in your browser.

`--as-of` sets the reference time used to flag open tickets past their SLA. Without it, the current time is used. SLA hours are counted as calendar hours, including nights and weekends. SLA compliance considers resolved tickets only; overdue open tickets are listed separately.

## Input format

The CSV file must contain these columns:

| Column | Example | Description |
|---|---|---|
| `ticket_id` | `INC-1001` | Unique ticket identifier |
| `created_at` | `2026-01-05 09:00` | Ticket creation date/time |
| `resolved_at` | `2026-01-05 11:30` | Resolution date/time, empty if open |
| `category` | `Access` | Ticket category |
| `priority` | `High` | Ticket priority |
| `status` | `Resolved` | Current status |
| `sla_hours` | `8` | SLA target in hours |

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Project structure

```text
supportops-dashboard/
├── supportops.py
├── data/
│   └── sample_tickets.csv
├── tests/
│   └── test_supportops.py
├── README.md
└── LICENSE
```

## Roadmap

- Filter reports by date range
- Add first-response time metrics
- Export charts as images
- Support Excel input
- Add a web interface with authentication and saved reports

## Notes

The sample dataset is synthetic and created only for demonstration. No real company or user data is included.

## Author

Matheus Dantas — Information Systems graduate with experience in IT support, systems, web development, and technology teaching, now focused on Product, Agile/Project, and IT Support roles.

- LinkedIn: https://www.linkedin.com/in/matheus-dantas-torres-maia-753374224
- GitHub: https://github.com/Mat-Dantas
