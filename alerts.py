"""AL-01 threshold alerts and AL-02 recommendations."""
from .models import Alert, NoiseRecord
from .predict import predict

THRESHOLD_DBA = 75  # start of the High band

# (minimum dBA, advice). Edit this list to maintain the rules.
RULES = [
    (90, "Leave the area if you can, or use hearing protection."),
    (75, "Limit your time near the source and close windows facing it."),
]


def advice(level):
    return [text for minimum, text in RULES if level >= minimum][:1]


def refresh_alerts(locations):
    for location in locations:
        for r in NoiseRecord.objects.filter(location=location, noise_level__gte=THRESHOLD_DBA):
            Alert.objects.get_or_create(location=location, source="measured", occurred_at=r.recorded_at,
                                        defaults={"value": r.noise_level, "threshold": THRESHOLD_DBA})
        Alert.objects.filter(location=location, source="predicted").delete()  # replace old forecasts
        result = predict(location)
        for moment, value in (result or {}).get("points", []):
            if value >= THRESHOLD_DBA:
                Alert.objects.create(location=location, source="predicted", occurred_at=moment,
                                     value=value, threshold=THRESHOLD_DBA)
