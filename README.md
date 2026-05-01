# Diopter

Diopter is a Python command-line tool that helps freelancers and small-business owners understand focus, capacity, pricing, and pruning through optical lens metaphors.

It turns service and client data into:

- **Depth-of-field scoring**: which services are sharp, soft, or blurry.
- **Aperture/capacity analysis**: whether your current client load fits your available hours and pricing.
- **Bokeh recommendations**: what to intentionally blur, deprioritize, reprice, or stop offering.
- **Chromatic aberration warnings**: where revenue, enjoyment, skill, demand, hours, and margin are misaligned.
- **Lens prescription reports** in text, JSON, or Markdown.

## Install

From the project directory:

```bash
python3 -m venv .venv
.venv/bin/pip install -e . pytest
```

## Quick examples

Create sample data:

```bash
diopter sample --output sample.csv
```

Analyze the sample as a human-readable report:

```bash
diopter analyze sample.csv --format text
```

Render Markdown:

```bash
diopter analyze sample.csv --format markdown > prescription.md
```

Render JSON for another tool:

```bash
diopter analyze sample.csv --format json
```

Score one service directly:

```bash
diopter score --revenue 6000 --hours 30 --enjoyment 9 --skill 8 --demand 8 --fit 9
```

`python -m diopter --help` is also supported.

## Data format

Input is CSV with a header row. The recommended columns are:

| Column | Required | Meaning |
|---|---:|---|
| `name` | yes | Service or client name |
| `type` | no | `service` or `client`; defaults to `service` |
| `revenue` | yes | Monthly or project revenue for this line |
| `hours` | yes | Hours spent for this line |
| `enjoyment` | yes | Owner enjoyment, 1-10 |
| `skill` | yes | Owner skill/quality, 1-10 |
| `demand` | yes | Market/client demand, 1-10 |
| `fit` | yes | Strategic fit, 1-10 |
| `clients` | no | Client count represented by the row; default 1 |
| `avg_hours_per_client` | no | Average monthly hours per client; defaults from `hours / clients` |
| `price` | no | Price/rate for the row; defaults to `revenue` |
| `variable_cost` | no | Direct cost for margin calculations; default 0 |

Scores are intentionally practical rather than academic: Diopter rewards revenue efficiency, enjoyment, skill, demand, and strategic fit while penalizing capacity drain and weak margins. The goal is to help owners make better focus decisions, not produce accounting statements.

## Run tests

```bash
.venv/bin/pytest tests/ -q
```

The required full quality-gate command is:

```bash
python3 -m venv .venv && .venv/bin/pip install -e . pytest && .venv/bin/pytest tests/ -q
```
