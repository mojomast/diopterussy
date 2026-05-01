from __future__ import annotations

import csv
import json
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, List, Sequence


REQUIRED_COLUMNS = {"name", "revenue", "hours", "enjoyment", "skill", "demand", "fit"}


@dataclass(frozen=True)
class ServiceRecord:
    name: str
    revenue: float
    hours: float
    enjoyment: float
    skill: float
    demand: float
    fit: float
    kind: str = "service"
    clients: int = 1
    avg_hours_per_client: float = 0.0
    price: float = 0.0
    variable_cost: float = 0.0

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("name is required")
        for attr in ("revenue", "hours", "enjoyment", "skill", "demand", "fit"):
            value = getattr(self, attr)
            if value < 0:
                raise ValueError(f"{attr} cannot be negative")
        for attr in ("enjoyment", "skill", "demand", "fit"):
            value = getattr(self, attr)
            if not 0 <= value <= 10:
                raise ValueError(f"{attr} must be between 0 and 10")
        if self.clients < 0:
            raise ValueError("clients cannot be negative")

    @property
    def hourly_rate(self) -> float:
        return safe_div(self.revenue, self.hours)

    @property
    def margin(self) -> float:
        return self.revenue - self.variable_cost

    @property
    def margin_rate(self) -> float:
        return safe_div(self.margin, self.revenue)


@dataclass(frozen=True)
class FocusScore:
    score: float
    band: str
    revenue_efficiency: float
    depth_of_field: str
    hourly_rate: float
    margin_rate: float
    explanation: str


@dataclass(frozen=True)
class CapacityAnalysis:
    available_hours: float
    used_hours: float
    utilization: float
    client_count: int
    average_hours_per_client: float
    weighted_rate: float
    aperture: str
    recommendation: str
    target_client_capacity: int


@dataclass(frozen=True)
class DiopterReport:
    services: List[dict]
    capacity: CapacityAnalysis
    focal_length: str
    depth_of_field_summary: dict
    bokeh: List[str]
    chromatic_aberrations: List[str]
    recommendations: List[str]
    sample_size: int

    def to_dict(self) -> dict:
        data = asdict(self)
        return data


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    return default if denominator == 0 else numerator / denominator


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def score_service(
    revenue: float,
    hours: float,
    enjoyment: float,
    skill: float,
    demand: float,
    fit: float,
    price: float | None = None,
    variable_cost: float = 0.0,
) -> FocusScore:
    """Score a single service on a 0-100 optical focus scale."""
    record = ServiceRecord(
        name="single service",
        revenue=float(revenue),
        hours=float(hours),
        enjoyment=float(enjoyment),
        skill=float(skill),
        demand=float(demand),
        fit=float(fit),
        price=float(price if price is not None else revenue),
        variable_cost=float(variable_cost),
    )
    hourly = record.hourly_rate
    revenue_efficiency = clamp((hourly / 150.0) * 100.0)  # $150/hr is treated as optically bright.
    margin_component = clamp(record.margin_rate * 100.0)
    alignment = (enjoyment * 0.22 + skill * 0.24 + demand * 0.20 + fit * 0.22) * 10.0
    efficiency = revenue_efficiency * 0.08 + margin_component * 0.04
    capacity_penalty = clamp(max(0.0, hours - 40.0) * 0.45, 0.0, 18.0)
    score = clamp(alignment + efficiency - capacity_penalty)

    if score >= 80:
        band = "prime focus"
    elif score >= 65:
        band = "sharp"
    elif score >= 45:
        band = "soft edge"
    else:
        band = "bokeh candidate"

    if skill >= 7 and enjoyment >= 7 and demand >= 6 and fit >= 6:
        dof = "in focus"
    elif skill < 5 or enjoyment < 5 or fit < 5:
        dof = "blurred edge"
    else:
        dof = "near focus"

    explanation = (
        f"{band}: {dof}, ${hourly:.0f}/hour, "
        f"enjoyment {enjoyment:.1f}, skill {skill:.1f}, demand {demand:.1f}, fit {fit:.1f}."
    )
    return FocusScore(
        score=round(score, 2),
        band=band,
        revenue_efficiency=round(revenue_efficiency, 2),
        depth_of_field=dof,
        hourly_rate=round(hourly, 2),
        margin_rate=round(record.margin_rate, 4),
        explanation=explanation,
    )


def row_to_record(row: dict, row_number: int) -> ServiceRecord:
    missing = [col for col in REQUIRED_COLUMNS if col not in row or str(row.get(col, "")).strip() == ""]
    if missing:
        raise ValueError(f"row {row_number} missing required columns: {', '.join(sorted(missing))}")

    def f(name: str, default: float = 0.0) -> float:
        raw = row.get(name, default)
        if raw is None or raw == "":
            return float(default)
        try:
            return float(raw)
        except ValueError as exc:
            raise ValueError(f"row {row_number} column {name} must be numeric") from exc

    clients = int(f("clients", 1) or 1)
    hours = f("hours")
    avg = f("avg_hours_per_client", safe_div(hours, clients))
    return ServiceRecord(
        name=str(row["name"]).strip(),
        kind=str(row.get("type") or row.get("kind") or "service").strip().lower(),
        revenue=f("revenue"),
        hours=hours,
        enjoyment=f("enjoyment"),
        skill=f("skill"),
        demand=f("demand"),
        fit=f("fit"),
        clients=clients,
        avg_hours_per_client=avg,
        price=f("price", f("revenue")),
        variable_cost=f("variable_cost", 0.0),
    )


def load_csv(path: str | Path) -> List[ServiceRecord]:
    path = Path(path)
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError("CSV must include a header row")
        records = [row_to_record(row, idx) for idx, row in enumerate(reader, start=2)]
    if not records:
        raise ValueError("CSV contains no data rows")
    return records


def analyze_capacity(records: Sequence[ServiceRecord], available_hours: float = 160.0) -> CapacityAnalysis:
    used = sum(r.hours for r in records)
    clients = sum(r.clients for r in records if r.clients) or len(records)
    avg_hours = safe_div(used, clients)
    revenue = sum(r.revenue for r in records)
    rate = safe_div(revenue, used)
    utilization = safe_div(used, available_hours)

    if utilization > 1.08:
        aperture = "too wide (overexposed)"
        recommendation = "Narrow the aperture: cap intake, raise prices, or prune low-focus work."
    elif utilization >= 0.82:
        aperture = "working aperture"
        recommendation = "Keep intake selective and reserve a small buffer for delivery polish."
    elif utilization >= 0.55:
        aperture = "balanced aperture"
        recommendation = "You have room for one or two well-fit opportunities without scattering focus."
    else:
        aperture = "narrow aperture (underfilled)"
        recommendation = "Open the aperture with focused marketing toward your sharpest services."

    target_capacity = int(max(1, available_hours * 0.82 / avg_hours)) if avg_hours else 0
    return CapacityAnalysis(
        available_hours=round(available_hours, 2),
        used_hours=round(used, 2),
        utilization=round(utilization, 4),
        client_count=int(clients),
        average_hours_per_client=round(avg_hours, 2),
        weighted_rate=round(rate, 2),
        aperture=aperture,
        recommendation=recommendation,
        target_client_capacity=target_capacity,
    )


def focal_length(records: Sequence[ServiceRecord]) -> str:
    skills = [r.skill for r in records]
    if len(skills) < 2:
        return "prime lens: one clear offer"
    spread = statistics.pstdev(skills)
    if spread < 1.1:
        return "telephoto specialist: consistent quality across a narrow-feeling field"
    if spread < 2.3:
        return "normal lens: balanced mix of specialization and flexibility"
    return "wide-angle generalist: broad field with uneven sharpness"


def bokeh_recommendations(records: Sequence[ServiceRecord], median_rate: float | None = None) -> List[str]:
    rates = [r.hourly_rate for r in records if r.hours > 0]
    threshold = (median_rate if median_rate is not None else (statistics.median(rates) if rates else 0.0)) * 0.72
    recs: List[str] = []
    for r in records:
        reasons = []
        if r.skill < 5:
            reasons.append("skill below focus threshold")
        if r.enjoyment < 5:
            reasons.append("low enjoyment")
        if r.fit < 5:
            reasons.append("weak strategic fit")
        if threshold and r.hourly_rate < threshold:
            reasons.append(f"rate ${r.hourly_rate:.0f}/hr is below optical floor ${threshold:.0f}/hr")
        if reasons:
            recs.append(f"Blur '{r.name}': " + "; ".join(reasons) + ".")
    return recs


def chromatic_aberrations(records: Sequence[ServiceRecord]) -> List[str]:
    warnings: List[str] = []
    rates = [r.hourly_rate for r in records if r.hours > 0]
    median_rate = statistics.median(rates) if rates else 0.0
    for r in records:
        if r.revenue >= 5000 and r.enjoyment <= 4:
            warnings.append(f"{r.name}: high revenue but low enjoyment may create burnout fringe.")
        if r.demand >= 8 and r.skill <= 5:
            warnings.append(f"{r.name}: demand is ahead of skill; improve capability before scaling.")
        if r.hours >= 35 and (r.margin_rate < 0.45 or (median_rate and r.hourly_rate < median_rate * 0.75)):
            warnings.append(f"{r.name}: high hours with low margin/rate is bending capacity at the edge.")
        if r.skill >= 8 and r.enjoyment <= 4:
            warnings.append(f"{r.name}: strong skill but low enjoyment is a classic chromatic split.")
    return warnings


def analyze_records(records: Sequence[ServiceRecord], available_hours: float = 160.0) -> DiopterReport:
    if not records:
        raise ValueError("at least one record is required")
    service_rows = []
    counts = {"in focus": 0, "near focus": 0, "blurred edge": 0}
    for r in records:
        s = score_service(r.revenue, r.hours, r.enjoyment, r.skill, r.demand, r.fit, r.price, r.variable_cost)
        counts[s.depth_of_field] += 1
        service_rows.append({"name": r.name, "type": r.kind, **asdict(s)})

    capacity = analyze_capacity(records, available_hours)
    bokeh = bokeh_recommendations(records)
    aberrations = chromatic_aberrations(records)
    sharpest = sorted(service_rows, key=lambda x: x["score"], reverse=True)[:3]
    recommendations = []
    if sharpest:
        recommendations.append("Magnify: " + ", ".join(row["name"] for row in sharpest) + ".")
    recommendations.append(capacity.recommendation)
    if bokeh:
        recommendations.append("Create intentional bokeh by removing, repricing, or packaging the blurriest offers.")
    if aberrations:
        recommendations.append("Correct chromatic aberration before adding more clients: fix misalignment first.")
    if counts["in focus"] == 0:
        recommendations.append("Define a prime-lens offer by combining your highest skill, enjoyment, demand, and fit.")

    return DiopterReport(
        services=service_rows,
        capacity=capacity,
        focal_length=focal_length(records),
        depth_of_field_summary=counts,
        bokeh=bokeh,
        chromatic_aberrations=aberrations,
        recommendations=recommendations,
        sample_size=len(records),
    )


def render_json(report: DiopterReport) -> str:
    return json.dumps(report.to_dict(), indent=2, sort_keys=True)


def render_markdown(report: DiopterReport) -> str:
    lines = [
        "# Diopter Lens Prescription",
        "",
        f"**Focal length:** {report.focal_length}",
        f"**Aperture:** {report.capacity.aperture} ({report.capacity.used_hours:g}/{report.capacity.available_hours:g} hours, {report.capacity.utilization:.0%} utilization)",
        f"**Weighted rate:** ${report.capacity.weighted_rate:.0f}/hour",
        "",
        "## Depth of Field",
        "",
        "| Service | Score | Band | Depth | Rate |",
        "|---|---:|---|---|---:|",
    ]
    for row in report.services:
        lines.append(f"| {row['name']} | {row['score']:.2f} | {row['band']} | {row['depth_of_field']} | ${row['hourly_rate']:.0f}/hr |")
    lines.extend(["", "## Bokeh / Pruning"])
    lines.extend([f"- {item}" for item in report.bokeh] or ["- No urgent bokeh candidates detected."])
    lines.extend(["", "## Chromatic Aberration Warnings"])
    lines.extend([f"- {item}" for item in report.chromatic_aberrations] or ["- No major aberrations detected."])
    lines.extend(["", "## Lens Prescription"])
    lines.extend([f"- {item}" for item in report.recommendations])
    return "\n".join(lines) + "\n"


def render_text(report: DiopterReport) -> str:
    lines = [
        "Diopter Lens Prescription",
        "==========================",
        f"Focal length: {report.focal_length}",
        f"Aperture: {report.capacity.aperture}",
        f"Capacity: {report.capacity.used_hours:g}/{report.capacity.available_hours:g} hours ({report.capacity.utilization:.0%}) across {report.capacity.client_count} clients",
        f"Weighted rate: ${report.capacity.weighted_rate:.0f}/hour; target capacity: {report.capacity.target_client_capacity} clients",
        "",
        "Depth of field:",
    ]
    for row in report.services:
        lines.append(f"- {row['name']}: {row['score']:.1f} ({row['band']}, {row['depth_of_field']}, ${row['hourly_rate']:.0f}/hr)")
    lines.append("")
    lines.append("Bokeh / pruning:")
    lines.extend([f"- {item}" for item in report.bokeh] or ["- No urgent bokeh candidates detected."])
    lines.append("")
    lines.append("Chromatic aberration warnings:")
    lines.extend([f"- {item}" for item in report.chromatic_aberrations] or ["- No major aberrations detected."])
    lines.append("")
    lines.append("Lens prescription:")
    lines.extend([f"- {item}" for item in report.recommendations])
    return "\n".join(lines) + "\n"


def sample_rows() -> List[dict]:
    return [
        {"name": "Brand Strategy Sprint", "type": "service", "revenue": 9000, "hours": 42, "enjoyment": 9, "skill": 9, "demand": 8, "fit": 10, "clients": 2, "avg_hours_per_client": 21, "price": 4500, "variable_cost": 700},
        {"name": "Website Maintenance", "type": "service", "revenue": 2400, "hours": 36, "enjoyment": 4, "skill": 8, "demand": 7, "fit": 4, "clients": 6, "avg_hours_per_client": 6, "price": 400, "variable_cost": 200},
        {"name": "Analytics Dashboard", "type": "service", "revenue": 5200, "hours": 32, "enjoyment": 7, "skill": 7, "demand": 9, "fit": 8, "clients": 2, "avg_hours_per_client": 16, "price": 2600, "variable_cost": 500},
        {"name": "Emergency Copy Edits", "type": "client", "revenue": 1200, "hours": 28, "enjoyment": 3, "skill": 6, "demand": 6, "fit": 3, "clients": 4, "avg_hours_per_client": 7, "price": 300, "variable_cost": 100},
        {"name": "Premium Advisory Retainer", "type": "service", "revenue": 7500, "hours": 20, "enjoyment": 8, "skill": 8, "demand": 7, "fit": 9, "clients": 1, "avg_hours_per_client": 20, "price": 7500, "variable_cost": 300},
    ]


def write_sample_csv(path: str | Path) -> None:
    rows = sample_rows()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
