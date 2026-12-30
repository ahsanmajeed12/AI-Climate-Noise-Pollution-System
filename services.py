import csv, io, json
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.parse import urlencode
from urllib.request import urlopen
from django.db import transaction
from django.utils import timezone
from .alerts import refresh_alerts
from .models import *

RANGES = {"temperature": (-90, 60), "humidity": (0, 100), "noise_level": (0, 140)}
FIELDS = {"climate": ["temperature", "humidity"], "noise": ["noise_level"]}


class ImportFailed(Exception):
    pass


def read_csv(upload, data_type):
    if not upload or not upload.name.lower().endswith(".csv"):
        raise ImportFailed("Unsupported file format. Please upload a .csv file.")
    if upload.size > 5 * 1024 * 1024:
        raise ImportFailed("File is larger than 5 MB.")
    try:
        reader = csv.DictReader(io.StringIO(upload.read().decode("utf-8-sig")))
        reader.fieldnames = [f.strip().lower() for f in reader.fieldnames or []]
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error):
        raise ImportFailed("The file could not be read as UTF-8 CSV.")
    missing = [f for f in ["location", "timestamp", *FIELDS[data_type]] if f not in reader.fieldnames]
    if missing:
        raise ImportFailed("Missing columns: " + ", ".join(missing))
    return rows


def fetch_nasa(location, latitude, longitude, start, end):
    query = urlencode({"parameters": "T2M,RH2M", "community": "RE", "latitude": latitude, "longitude": longitude,
                       "start": f"{start:%Y%m%d}", "end": f"{end:%Y%m%d}", "format": "JSON"})
    try:
        with urlopen(f"https://power.larc.nasa.gov/api/temporal/daily/point?{query}", timeout=30) as response:
            data = json.load(response)["properties"]["parameter"]
        # -999 is NASA's "no value" marker
        clean = lambda v: "" if v == -999 else str(v)
        return [{"location": location, "timestamp": f"{d[:4]}-{d[4:6]}-{d[6:]}",
                 "temperature": clean(t), "humidity": clean(data["RH2M"][d])} for d, t in data["T2M"].items()]
    except (OSError, ValueError, KeyError):
        raise ImportFailed("The dataset service could not be reached or returned bad data.")


def parse_time(text):
    """Returns (datetime, was_corrected)."""
    try:
        value, fixed = datetime.fromisoformat(text), False
    except ValueError:
        value, fixed = datetime.strptime(text, "%d/%m/%Y %H:%M"), True
    return (value if value.tzinfo else timezone.make_aware(value)), fixed


def clean_row(row, data_type):
    """Returns (values or None, [(field, reason, action)])."""
    values, issues = {}, []
    for field in ["location", "timestamp", *FIELDS[data_type]]:
        raw = row.get(field) or ""
        text = raw.strip()
        if not text:
            return None, [(field, "Missing value", "removed")]
        fixed = text != raw
        try:
            if field == "location":
                if len(text) > 100:
                    raise ValueError
                values[field] = text
            elif field == "timestamp":
                values[field], reformatted = parse_time(text)
                fixed = fixed or reformatted
            else:
                number = Decimal(text.replace(",", "."))
                fixed = fixed or "," in text
                low, high = RANGES[field]
                if not number.is_finite() or not low <= number <= high:
                    return None, [(field, "Value out of range", "removed")]
                values[field] = number.quantize(Decimal("0.01"), ROUND_HALF_UP)
        except (ValueError, InvalidOperation):
            return None, [(field, "Unreadable value", "removed")]
        if fixed:
            issues.append((field, "Format corrected", "corrected"))
    return values, issues


@transaction.atomic  # a failed import leaves nothing behind
def import_rows(rows, data_type, source_type, name, user):
    dataset = Dataset.objects.create(name=name[:200], data_type=data_type, source_type=source_type, imported_by=user)
    model = ClimateRecord if data_type == "climate" else NoiseRecord
    records, issues, corrected = [], [], 0
    for number, row in enumerate(rows, start=2):  # row 1 is the header
        values, found = clean_row(row, data_type)
        issues += [(number, *issue) for issue in found]
        if values:
            corrected += bool(found)
            place, _ = Location.objects.get_or_create(name=values.pop("location"))
            records.append(model(dataset=dataset, location=place, recorded_at=values.pop("timestamp"), **values))
    model.objects.bulk_create(records)
    report = CleaningReport.objects.create(dataset=dataset, total_rows=len(rows), accepted_rows=len(records),
                                           corrected_rows=corrected, removed_rows=len(rows) - len(records))
    CleaningIssue.objects.bulk_create(CleaningIssue(report=report, row_number=n, field_name=f, reason=r, action=a)
                                      for n, f, r, a in issues)
    if data_type == "noise":
        refresh_alerts({r.location for r in records})
    return dataset


def classify(level):
    if level < 55: return "Low"
    if level < 75: return "Moderate"
    if level < 90: return "High"
    return "Very High"


def trend(levels):
    half = len(levels) // 2
    if not half:
        return "Insufficient data"
    change = (sum(levels[-half:]) - sum(levels[:half])) / half
    return "Increasing" if change >= 1 else "Decreasing" if change <= -1 else "Stable"
