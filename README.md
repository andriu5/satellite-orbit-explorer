# Satellite Orbit Explorer

From public orbital data to ground tracks, speed profiles and Google Earth: four satellites, one per orbital regime, propagated over 24 hours with my own Kepler propagator.

Built for **Challenge 3 of Space Career Week 2026 (GNSS Academy)**, then extended with an observer on the ground: azimuth, elevation and passes seen from Chile, checked against SGP4.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1eS8dOXTkP6BUwUYap-CUI44beqfEbM_l?usp=sharing)

**[Project page](https://andriu5.github.io/aalvearcportfolio.github.io/case-soe.html) · [Interactive 3D viewer](https://andriu5.github.io/aalvearcportfolio.github.io/orbits-3d.html)**

![3D view of the four orbits in Earth-fixed axes](media/orbits_3d.png)

## What it does

1. **Reads the orbit.** Loads CelesTrak GP data (OMM JSON) for four satellites and converts the mean motion, eccentricity and angles into classical orbital elements.
2. **Propagates it.** Solves Kepler's equation every 5 s for 24 hours (17,281 positions per satellite), starting 2026-11-10 00:00 UTC.
3. **Lets the Earth turn underneath.** Rotates each position from the inertial frame to the Earth-fixed frame (ECEF) to get latitude and longitude.
4. **Shows the results.** Ground tracks on a world map, speed over time, a text report, and KML files to watch the satellites in Google Earth.

## Four satellites, four regimes

| Satellite | Regime | Period | Perigee–apogee | Inclination | Speed |
|---|---|---|---|---|---|
| PULSAR-0 | LEO | 1.58 h | 500–506 km | 97.5° | 7.61 km/s |
| Galileo 29 (GSAT0225) | MEO | 14.08 h | 23,217–23,227 km | 55.2° | 3.67 km/s |
| SES-5 | GEO | 23.94 h | 35,778–35,794 km | 0.05° | 3.07 km/s |
| QZS-2 (Michibiki-2) | IGSO | 23.94 h | 32,650–38,935 km | 39.3° | 2.85–3.31 km/s |

Full numbers, including the parsed elements and epoch ages, are in [`outputs/orbit_report.txt`](outputs/orbit_report.txt).

![Ground tracks of the four satellites over 24 hours](outputs/ground_tracks.png)

- **PULSAR-0** draws about 15 laps a day, each one shifted west as the Earth turns: it covers almost the whole planet.
- **Galileo 29** traces a slow, wide wave up to 55° north and south.
- **SES-5** is a single dot near 0° latitude, 5° E: it stays over the same spot.
- **QZS-2** draws a figure eight that lingers over Japan, where QZSS is meant to help.

![Orbital speed of each satellite over 24 hours](outputs/velocity_timeseries.png)

Only QZS-2 really changes speed (e = 0.075): it speeds up near perigee and slows down near apogee. The other three orbits are almost circular, so their curves vary by less than 0.01 km/s.

![Animated ground tracks](media/ground_tracks_animation.gif)

## Extra: what a station in Chile sees

The workshop works in global frames. I added the local view from a public site, the Concón dunes (Maidenhead square FF47fb), with a 10° elevation mask:

- Observer position in ECEF, line-of-sight vector, rotation to the local East-North-Up frame, then azimuth and elevation (`extras/extra3_az_el_passes.py`).
- Sanity checks with known geometry, all passing: zenith = 90°, a GEO satellite at 5° E seen from (0°, 5° E) = 90°, antipode = −90°, azimuth 0° to the north and 90° to the east. SES-5 seen from Concón sits low in the east-northeast (Az 82.6°, El 2.6°), as expected.
- For the ISS and Meteor M2-3 and M2-4 over 24 hours, the model finds **12 passes above 10°**. Skyfield (SGP4 with a WGS84 observer) finds the same 12, with culmination within 2–22 s and maximum elevation within ±2°, except one high ISS pass 7.5 h after its epoch (43.9° against 51.4°), where the missing J2 and drag show (`extras/extra3_verify_sgp4.py`).

![Sky plot and elevation of the passes over Concón](extras/out/sky_plot_passes.png)

Later I received these satellites for real with an RTL-SDR: see my [RTL-SDR station guides](https://andriu5.github.io/aalvearcportfolio.github.io/radio/index.html) and the [satellite pass viewer](https://github.com/andriu5/satellite-pass-viewer).

## Google Earth

Open the KML files in Google Earth (desktop or web):

- `outputs/orbit_animation.kml`: the four satellites moving over 24 hours (use the time slider).
- `outputs/orbit_tracks_ecef.kml`: the full orbits in 3D.
- `extras/out/observer_passes.kml`: the Concón station and the line of sight during each pass.

![The orbits in Google Earth](media/google_earth_globe_cropped.gif)

## Run it

The notebook is written for Google Colab (badge above). It needs the workshop inputs, `orbit_workshop_inputs.zip`, whose world map coastline is course material and is not included here. To run it locally with Jupyter, change its two Colab paths first:

```bash
pip install -r requirements.txt
jupyter notebook notebooks/Satellite_Orbit_Explorer.ipynb
```

The [notebook notes](notebooks/README.md) explain each stage, the inputs, the outputs and the checks to expect. The extras are notebook cells: paste them after the last stage, as each file's header explains.

## Honest limitations

This is a teaching model, not a precision orbit predictor. It propagates GP mean elements with two-body Kepler motion over a spherical Earth: no J2, drag or third bodies. That holds well for a day, but errors grow with time from each epoch. QZS-2's elements were already 24 days old (epoch 2026-10-17), so its trajectory is kept as an example of stale data.

## Repository layout

```
notebooks/   The Colab notebook of the challenge
data/        CelesTrak GP records (OMM JSON) and the data manifest of the workshop
outputs/     Ground tracks, speed plot, text report and KML files
extras/      Extra challenge 3 (azimuth, elevation, passes, SGP4 check) and the 3D/animation visuals
tools/       export_web_data.py: notebook orbits -> outputs/orbits_web.js for the CesiumJS 3D viewer
media/       Images used in this README
```

## Data and credits

- Orbital data: [CelesTrak](https://celestrak.org) GP records retrieved on 2026-11-10 (see `data/data_manifest.json` for each source URL and epoch).
- Challenge and workshop: [GNSS Academy](https://gnssacademy.com), Space Career Week 2026.

## License

Code: MIT, see [LICENSE](LICENSE). CelesTrak data keeps its own terms of use.
