"""AI-01: Linear Regression on time of day and overall trend."""
import math
from datetime import timedelta
from django.utils import timezone
from sklearn.linear_model import LinearRegression
from .models import NoiseRecord

MINIMUM = 24


def features(moment, first):
    local = timezone.localtime(moment)
    angle = 2 * math.pi * (local.hour + local.minute / 60) / 24
    return [(moment - first).total_seconds() / 86400, math.sin(angle), math.cos(angle)]


def predict(location):
    """Next 24 hours after the last record, or None if there is too little data."""
    records = list(NoiseRecord.objects.filter(location=location).order_by("recorded_at"))
    times = [r.recorded_at for r in records]
    if len(records) < MINIMUM or times[-1] - times[0] < timedelta(days=1):
        return None
    x = [features(t, times[0]) for t in times]
    y = [float(r.noise_level) for r in records]
    cut = int(len(x) * 0.8)  # test on the newest 20 percent
    check = LinearRegression().fit(x[:cut], y[:cut]).predict(x[cut:])
    error = sum(abs(a - b) for a, b in zip(check, y[cut:])) / len(check)
    model = LinearRegression().fit(x, y)
    future = [times[-1] + timedelta(hours=h) for h in range(1, 25)]
    values = model.predict([features(t, times[0]) for t in future])
    return {"error": round(error, 1),
            "points": [(t, round(min(max(float(v), 0), 140), 1)) for t, v in zip(future, values)]}
