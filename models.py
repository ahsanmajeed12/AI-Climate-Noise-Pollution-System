from django.conf import settings
from django.db import models


class Location(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Dataset(models.Model):
    name = models.CharField(max_length=200)
    data_type = models.CharField(max_length=10)  # climate / noise
    source_type = models.CharField(max_length=10)  # csv / api
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    imported_at = models.DateTimeField(auto_now_add=True)


class CleaningReport(models.Model):
    dataset = models.OneToOneField(Dataset, on_delete=models.CASCADE, related_name="report")
    total_rows = models.PositiveIntegerField()
    accepted_rows = models.PositiveIntegerField()
    corrected_rows = models.PositiveIntegerField()
    removed_rows = models.PositiveIntegerField()


class CleaningIssue(models.Model):
    report = models.ForeignKey(CleaningReport, on_delete=models.CASCADE, related_name="issues")
    row_number = models.PositiveIntegerField()
    field_name = models.CharField(max_length=30)
    reason = models.CharField(max_length=100)
    action = models.CharField(max_length=10)  # removed / corrected


class EnvironmentalRecord(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    recorded_at = models.DateTimeField()

    class Meta:
        abstract = True
        ordering = ["recorded_at"]


class ClimateRecord(EnvironmentalRecord):
    temperature = models.DecimalField(max_digits=5, decimal_places=2)
    humidity = models.DecimalField(max_digits=5, decimal_places=2)


class NoiseRecord(EnvironmentalRecord):
    noise_level = models.DecimalField(max_digits=5, decimal_places=2)


class Alert(models.Model):
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    source = models.CharField(max_length=10)  # measured / predicted
    occurred_at = models.DateTimeField()
    value = models.DecimalField(max_digits=5, decimal_places=2)
    threshold = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        ordering = ["-occurred_at"]
