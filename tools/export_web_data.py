"""Export the notebook's orbits to a compact JavaScript file for the 3D web viewer (CesiumJS).

Usage: python tools/export_web_data.py [output.js] [--step 60]

Reads outputs/orbit_tracks_ecef.kml (17,281 Earth-fixed positions per satellite, every 5 s,
written by the notebook) and writes, for each satellite:
  - Earth-fixed x, y, z [km] every --step seconds, rebuilt on the same sphere as the notebook
    (R = 6378.137 km), so the viewer shows exactly the computed orbits;
  - the inertial speed [km/s] at the same instants, from the positions rotated to an
    Earth-centred inertial frame with GMST and differentiated over 5 s.
The speeds are checked against the ranges in outputs/orbit_report.txt.
"""
import argparse
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
KML = ROOT / "outputs" / "orbit_tracks_ecef.kml"
R_EARTH_KM = 6378.137
START = datetime(2026, 11, 10, tzinfo=timezone.utc)
DT_S = 5

# Orbital regime and summary per NORAD id (from outputs/orbit_report.txt)
INFO = {
    64541: dict(regime="LEO", period_h=1.578, perigee_km=500.0, apogee_km=505.6, inc_deg=97.484, v_report=(7.608, 7.614)),
    59598: dict(regime="MEO", period_h=14.078, perigee_km=23217.4, apogee_km=23226.8, inc_deg=55.219, v_report=(3.669, 3.670)),
    38652: dict(regime="GEO", period_h=23.935, perigee_km=35778.1, apogee_km=35794.2, inc_deg=0.051, v_report=(3.074, 3.075)),
    42738: dict(regime="IGSO", period_h=23.940, perigee_km=32649.6, apogee_km=38934.8, inc_deg=39.250, v_report=(2.853, 3.313)),
}


def kml_color(aabbggrr):
    """KML colour (aabbggrr) -> CSS #rrggbb."""
    return "#" + aabbggrr[6:8] + aabbggrr[4:6] + aabbggrr[2:4]


def gmst_rad(t):
    """Greenwich mean sidereal time (IAU 1982, simplified), radians."""
    jd = t.timestamp() / 86400.0 + 2440587.5
    return math.radians((280.46061837 + 360.98564736629 * (jd - 2451545.0)) % 360.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", nargs="?", default=str(ROOT / "outputs" / "orbits_web.js"))
    ap.add_argument("--step", type=int, default=60, help="seconds between exported samples")
    args = ap.parse_args()
    every = args.step // DT_S

    text = KML.read_text(encoding="utf-8")
    colors = {int(n): kml_color(c) for n, c in re.findall(r'<Style id="sat(\d+)">.*?<color>(\w{8})</color>', text, re.S)}
    n_samples = None
    theta = None
    sats = []
    for name, body in re.findall(r"<Placemark><name>(.*?)</name>(.*?)</Placemark>", text, re.S):
        norad = int(re.search(r"\[(\d+)\]", name)[1])
        coords = np.array([[float(v) for v in p.split(",")]
                           for p in re.search(r"<coordinates>(.*?)</coordinates>", body, re.S)[1].split()])
        if n_samples is None:
            n_samples = len(coords)
            theta = np.array([gmst_rad(START + timedelta(seconds=DT_S * i)) for i in range(n_samples)])
        lon, lat = np.radians(coords[:, 0]), np.radians(coords[:, 1])
        r = R_EARTH_KM + coords[:, 2] / 1000.0
        x, y, z = r * np.cos(lat) * np.cos(lon), r * np.cos(lat) * np.sin(lon), r * np.sin(lat)

        # Earth-fixed -> inertial: rotate by +GMST about z, then central differences
        xi = x * np.cos(theta) - y * np.sin(theta)
        yi = x * np.sin(theta) + y * np.cos(theta)
        eci = np.stack([xi, yi, z], axis=1)
        speed = np.linalg.norm(np.gradient(eci, DT_S, axis=0), axis=1)

        info = INFO[norad]
        lo, hi = info["v_report"]
        assert lo - 0.01 <= speed.min() and speed.max() <= hi + 0.01, (name, speed.min(), speed.max(), info["v_report"])

        idx = np.arange(0, n_samples, every)
        xyz = np.round(np.stack([x[idx], y[idx], z[idx]], axis=1), 1).ravel().tolist()
        sats.append(dict(name=re.sub(r"\s*\[\d+\]", "", name), norad=norad, color=colors[norad], **{k: v for k, v in info.items() if k != "v_report"},
                         xyz=xyz, v=np.round(speed[idx], 3).tolist()))
        print(f"{name:32s} {len(idx)} samples, speed {speed.min():.3f}-{speed.max():.3f} km/s (report {lo}-{hi})")

    data = dict(source="Satellite Orbit Explorer (Space Career Week 2026, GNSS Academy): two-body Kepler propagation of "
                       "CelesTrak GP data retrieved 2026-11-10T16:30:32Z, spherical Earth, Earth-fixed frame.",
                start=START.strftime("%Y-%m-%dT%H:%M:%SZ"), step_s=args.step, n=len(range(0, n_samples, every)),
                r_earth_km=R_EARTH_KM, sats=sats)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("window.ORBIT_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
