from django import forms
from .models import Location


class DateRange(forms.Form):
    start = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            raise forms.ValidationError("Start date must be on or before end date.")
        return data


class FilterForm(DateRange):
    location = forms.ModelChoiceField(Location.objects.order_by("name"))


class ImportForm(forms.Form):
    data_type = forms.ChoiceField(choices=[("climate", "Climate"), ("noise", "Noise")])
    source = forms.ChoiceField(choices=[("csv", "CSV file"), ("api", "NASA POWER (climate only)")])
    file = forms.FileField(required=False)
    location = forms.CharField(required=False, max_length=100)
    latitude = forms.FloatField(required=False, min_value=-90, max_value=90)
    longitude = forms.FloatField(required=False, min_value=-180, max_value=180)
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        if data.get("source") == "api":
            if data.get("data_type") != "climate":
                raise forms.ValidationError("NASA POWER provides climate data only.")
            needed = ("location", "latitude", "longitude", "start", "end")
            if any(data.get(f) in (None, "") for f in needed):
                raise forms.ValidationError("Fill in location, latitude, longitude, start and end.")
            if data["start"] > data["end"] or (data["end"] - data["start"]).days > 365:
                raise forms.ValidationError("Choose a date range of up to one year, start first.")
        return data
