from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.test import TestCase
from accounts.models import User
from . import services
from .models import *


class SprintTwoTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("a@example.com", "Admin", "Green-Terra-2026")
        self.user = User.objects.create_user("u@example.com", "User", "Green-Terra-2026")
        self.client.force_login(self.admin)

    def upload(self, text, kind="noise", name="data.csv"):
        return self.client.post("/datasets/", {"data_type": kind, "source": "csv",
                                               "file": SimpleUploadedFile(name, text.encode())}, follow=True)

    def noise(self, *levels):
        return "location,timestamp,noise_level\n" + "".join(
            f"A,2026-11-07T{i:02d}:00,{v}\n" for i, v in enumerate(levels))

    def view(self, start="2026-11-07", end="2026-11-07"):
        return self.client.get("/noise/", {"location": Location.objects.get().pk, "start": start, "end": end})

    def test_import_cleans_and_reports(self):
        self.assertContains(self.upload(self.noise(50, "", " 60 ", 141, "abc", "nan")), "2 accepted, 1 corrected, 4 removed")

    def test_humidity_limits(self):
        text = "location,timestamp,temperature,humidity\n" + "".join(
            f"A,2026-11-07T01:00,20,{h}\n" for h in (0, 100, -0.1, 100.1))
        self.upload(text, "climate")
        self.assertEqual(ClimateRecord.objects.count(), 2)

    def test_bad_files_are_rejected(self):
        self.assertContains(self.upload("x", name="report.pdf"), "Unsupported file format")
        self.assertContains(self.upload("location,timestamp\n"), "Missing columns: noise_level")
        self.assertEqual(Dataset.objects.count(), 0)

    def test_registered_user_cannot_import(self):
        self.client.force_login(self.user)
        self.assertEqual(self.upload(self.noise(50)).status_code, 403)
        self.assertEqual(Dataset.objects.count(), 0)

    def test_failed_save_rolls_back(self):
        with patch.object(NoiseRecord.objects, "bulk_create", side_effect=DatabaseError):
            with self.assertRaises(DatabaseError):
                services.import_rows([{"location": "A", "timestamp": "2026-11-07", "noise_level": "50"}],
                                     "noise", "csv", "x", self.admin)
        self.assertEqual((Dataset.objects.count(), Location.objects.count()), (0, 0))

    def test_noise_view_trend_severity_and_dates(self):
        self.upload(self.noise(50, 52, 60, 62))
        response = self.view()
        self.assertContains(response, "Trend: Increasing")
        self.assertContains(response, "Moderate")
        self.assertContains(self.view("2026-11-10", "2026-11-01"), "Start date must be")
        self.assertContains(self.view("2026-01-01", "2026-01-02"), "No data for this period")

    def test_boundaries(self):
        self.assertEqual([services.classify(v) for v in (54.9, 55, 74.9, 75, 89.9, 90)],
                         ["Low", "Moderate", "Moderate", "High", "High", "Very High"])
        self.assertEqual([services.trend(v) for v in ([60, 61], [60, 59], [60, 60.9], [60])],
                         ["Increasing", "Decreasing", "Stable", "Insufficient data"])

    def test_api(self):
        self.upload(self.noise(50))
        ok = self.client.get("/api/noise/", {"location": Location.objects.get().pk, "start": "2026-11-07", "end": "2026-11-07"})
        self.assertEqual(ok.json()["records"][0]["severity"], "Low")
        self.assertEqual(self.client.get("/api/noise/").status_code, 400)
        self.client.logout()
        self.assertEqual(self.client.get("/api/noise/").status_code, 403)

    def test_nasa_success_and_failure(self):
        form = {"data_type": "climate", "source": "api", "location": "Lahore", "latitude": 31.5,
                "longitude": 74.3, "start": "2026-11-01", "end": "2026-11-02"}
        with patch.object(services, "urlopen", side_effect=OSError):
            self.assertContains(self.client.post("/datasets/", form), "could not be reached")
        body = b'{"properties":{"parameter":{"T2M":{"20261101":25,"20261102":-999},"RH2M":{"20261101":50,"20261102":50}}}}'
        with patch.object(services, "urlopen") as fake:
            fake.return_value.__enter__.return_value.read.return_value = body
            self.assertContains(self.client.post("/datasets/", form, follow=True), "1 accepted, 0 corrected, 1 removed")
