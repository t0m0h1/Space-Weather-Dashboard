import os
import csv
import io
from datetime import datetime, timedelta, timezone
import requests
from flask import Flask, render_template, jsonify, Response

app = Flask(__name__)

# ===== Config =====
NASA_API_KEY = os.getenv("NASA_API_KEY", "DEMO_KEY")  # Use real key if you have one
# Time window for recent events
LOOKBACK_HOURS = int(os.getenv("LOOKBACK_HOURS", "48"))

# ===== Helpers =====
def utc_now():
    return datetime.now(timezone.utc)

def iso_date(d):
    return d.strftime("%Y-%m-%d")

def within_lookback(ts_iso):
    try:
        ts = datetime.fromisoformat(ts_iso.replace("Z", "+00:00"))
        return (utc_now() - ts) <= timedelta(hours=LOOKBACK_HOURS)
    except Exception:
        return False

# ===== Data Fetchers =====
def fetch_nasa_flares(start_date, end_date):
    """NASA DONKI solar flares between dates (inclusive)."""
    url = (
        "https://api.nasa.gov/DONKI/FLR"
        f"?startDate={start_date}&endDate={end_date}&api_key={NASA_API_KEY}"
    )
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json() or []
        events = []
        for item in data:
            peak_time = item.get("peakTime") or item.get("beginTime") or item.get("endTime")
            class_type = item.get("classType")
            source = (item.get("sourceLocation") or "").strip()
            link = (item.get("link") or "").strip()
            if peak_time:
                events.append({
                    "timestamp": peak_time,
                    "source": "NASA DONKI",
                    "type": "Solar Flare",
                    "level": class_type or "",
                    "kp_index": "",
                    "summary": f"Flare {class_type or '?'} at {source or 'Unknown region'}",
                    "link": link,
                })
        return events
    except Exception:
        # Fallback sample
        sample_time = iso_date(utc_now()) + "T12:34:56Z"
        return [{
            "timestamp": sample_time,
            "source": "NASA DONKI (sample)",
            "type": "Solar Flare",
            "level": "M1.2",
            "kp_index": "",
            "summary": "Sample flare M1.2",
            "link": "",
        }]

def fetch_noaa_kp():
    """Fetch recent Kp index from NOAA SWPC. Uses a commonly available JSON feed.
    Falls back to a sample if the live feed is unavailable.
    """
    urls = [
        "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json",
        "https://services.swpc.noaa.gov/json/planetary_k_index.json",
    ]
    for url in urls:
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200:
                data = r.json() or []
                events = []
                for item in data[-24:]:
                    ts = item.get("time_tag") or item.get("timeTag") or item.get("time")
                    kp = item.get("kp_index") or item.get("kpIndex") or item.get("kp")
                    if ts and kp is not None:
                        events.append({
                            "timestamp": ts,
                            "source": "NOAA SWPC",
                            "type": "Geomagnetic Activity",
                            "level": "",
                            "kp_index": str(kp),
                            "summary": f"Kp={kp}",
                            "link": "https://www.swpc.noaa.gov/products/planetary-k-index",
                        })
                if events:
                    return events
        except Exception:
            continue
    sample_time = iso_date(utc_now()) + "T13:00:00Z"
    return [{
        "timestamp": sample_time,
        "source": "NOAA SWPC (sample)",
        "type": "Geomagnetic Activity",
        "level": "",
        "kp_index": "5",
        "summary": "Sample Kp=5 (G1 storm)",
        "link": "https://www.swpc.noaa.gov/products/planetary-k-index",
    }]

# ===== Aggregation & Alert Logic =====
def aggregate_space_weather():
    end = utc_now()
    start = end - timedelta(hours=LOOKBACK_HOURS)
    nasa = fetch_nasa_flares(iso_date(start), iso_date(end))
    noaa = fetch_noaa_kp()

    events = [e for e in (nasa + noaa) if within_lookback(e.get("timestamp", ""))]

    alert = compute_alert(events)
    return {
        "generated_at": utc_now().isoformat(),
        "lookback_hours": LOOKBACK_HOURS,
        "alert": alert,
        "events": events,
    }

def compute_alert(events):
    severity = "Calm"
    reasons = []
    for e in events:
        if e["type"] == "Solar Flare":
            level = (e.get("level") or "").upper()
            if level.startswith("X"):
                severity = "Severe"
                reasons.append(f"X-class flare: {level}")
            elif level.startswith("M") and severity != "Severe":
                severity = "Moderate"
                reasons.append(f"M-class flare: {level}")
        if e["type"] == "Geomagnetic Activity":
            try:
                kp = float(e.get("kp_index") or 0)
            except ValueError:
                kp = 0.0
            if kp >= 7:
                severity = "Severe"
                reasons.append(f"Kp≥7 (observed {kp})")
            elif kp >= 5 and severity not in ("Severe",):
                severity = "Moderate"
                reasons.append(f"Kp≥5 (observed {kp})")
    if not reasons:
        reasons.append("No significant events in window")
    return {"severity": severity, "reasons": reasons}

# ===== Routes =====
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/space-weather")
def api_space_weather():
    data = aggregate_space_weather()
    return jsonify(data)

@app.route("/export.csv")
def export_csv():
    data = aggregate_space_weather()
    events = data.get("events", [])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["timestamp", "source", "type", "level", "kp_index", "summary", "link"])
    for e in events:
        writer.writerow([
            e.get("timestamp", ""),
            e.get("source", ""),
            e.get("type", ""),
            e.get("level", ""),
            e.get("kp_index", ""),
            e.get("summary", ""),
            e.get("link", ""),
        ])

    csv_bytes = output.getvalue().encode("utf-8")
    output.close()

    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=space_weather_export.csv"
        },
    )

@app.route("/healthz")
def healthz():
    return {"ok": True}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
