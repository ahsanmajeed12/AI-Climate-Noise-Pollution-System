from pathlib import Path
from django.conf import settings
from django.test import TestCase
from accounts.models import User
from . import alerts, services
from .models import Alert, Location
from .predict import predict


class SprintThreeTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("a@example.com", "Admin", "Green-Terra-2026")
        self.client.force_login(self.admin)

    def load(self, name="noise_hourly_demo.csv"):
        text = (Path(settings.BASE_DIR) / "sample_data" / name).read_text().splitlines()
        header = text[0].split(",")
        services.import_rows([dict(zip(header, line.split(","))) for line in text[1:]], "noise", "csv", name, self.admin)
        return Location.objects.get()

    def test_prediction(self):
        place = self.load()
        result = predict(place)
        self.assertEqual(len(result["points"]), 24)
        self.assertLess(result["error"], 3)
        self.assertContains(self.client.get("/predictions/", {"location": place.pk}), "Linear Regression")

    def test_too_little_data(self):
        place = self.load("noise_demo.csv")
        self.assertIsNone(predict(place))
        self.assertContains(self.client.get("/predictions/", {"location": place.pk}), "Not enough data")
        self.assertEqual(self.client.get("/predictions/?location=abc").status_code, 200)

    def test_alerts_and_advice(self):
        self.load()
        self.assertTrue(Alert.objects.filter(source="measured").exists())
        self.assertTrue(Alert.objects.filter(source="predicted").exists())
        self.assertFalse(Alert.objects.filter(value__lt=75).exists())
        self.assertContains(self.client.get("/alerts/"), "threshold 75")
        self.assertEqual((alerts.advice(74.9), len(alerts.advice(75)), len(alerts.advice(95))), ([], 1, 1))

    def test_dashboard_and_local_time(self):
        place = self.load("noise_demo.csv")
        response = self.client.get("/", {"location": place.pk, "start": "2026-11-07", "end": "2026-11-07"})
        self.assertContains(response, "2026-11-07T08:00:00+05:00")
        self.assertContains(response, "No data for this period")  # no climate data

    def test_login_required(self):
        self.client.logout()
        for url in ("/predictions/", "/alerts/"):
            self.assertEqual(self.client.get(url).status_code, 302)
