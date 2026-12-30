from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from . import alerts, services
from .forms import FilterForm, ImportForm
from .predict import predict
from .models import Alert, ClimateRecord, Dataset, Location, NoiseRecord


def require_admin(user):
    if not user.is_administrator():
        raise PermissionDenied


@login_required
def import_dataset(request):
    require_admin(request.user)
    form = ImportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            if d["source"] == "csv":
                rows, name = services.read_csv(d["file"], d["data_type"]), d["file"].name
            else:
                rows = services.fetch_nasa(d["location"], d["latitude"], d["longitude"], d["start"], d["end"])
                name = f"NASA POWER {d['location']}"
            dataset = services.import_rows(rows, d["data_type"], d["source"], name, request.user)
            return redirect("summary", dataset.pk)
        except services.ImportFailed as error:
            form.add_error(None, str(error))
    return render(request, "env/import.html", {"form": form})


@login_required
def summary(request, pk):
    require_admin(request.user)
    return render(request, "env/summary.html", {"dataset": get_object_or_404(Dataset, pk=pk)})


def query(params, kind):
    form = FilterForm(params or None)
    result = {"form": form, "kind": kind, "rows": None, "trend": None}
    if form.is_valid():
        d = form.cleaned_data
        model = ClimateRecord if kind == "climate" else NoiseRecord
        records = model.objects.filter(location=d["location"], recorded_at__date__range=(d["start"], d["end"])).order_by("recorded_at", "pk")
        fields = services.FIELDS[kind]
        result["rows"] = [{"time": timezone.localtime(r.recorded_at).isoformat(), **{f: float(getattr(r, f)) for f in fields}} for r in records]
        if kind == "noise":
            for row in result["rows"]:
                row["severity"] = services.classify(row["noise_level"])
            result["trend"] = services.trend([r.noise_level for r in records])
    return result


@login_required
def records(request, kind):
    return render(request, "env/records.html", query(request.GET, kind))


@api_view(["GET"])  # signed-in users only (see REST_FRAMEWORK setting)
def records_api(request, kind):
    result = query(request.query_params, kind)
    if result["rows"] is None:
        return Response(result["form"].errors or {"detail": "location, start and end are required."}, status=400)
    return Response({"records": result["rows"], "trend": result["trend"]})


@login_required
def predictions(request):
    places = Location.objects.filter(noiserecord__isnull=False).distinct().order_by("name")
    chosen = places.filter(pk=request.GET["location"]).first() if request.GET.get("location", "").isdigit() else None
    result = predict(chosen) if chosen else None
    rows = [{"time": timezone.localtime(t).isoformat(), "predicted_dBA": v} for t, v in result["points"]] if result else []
    return render(request, "env/predictions.html", {"places": places, "chosen": chosen, "result": result, "rows": rows})


@login_required
def alert_list(request):
    items = list(Alert.objects.select_related("location")[:100])
    for item in items:
        item.advice = alerts.advice(item.value)
    return render(request, "env/alerts.html", {"alerts": items})
