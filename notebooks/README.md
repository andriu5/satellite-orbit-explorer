# Notebook

`Satellite_Orbit_Explorer.ipynb` is my solution to Challenge 3 of Space Career Week 2026 (GNSS Academy), originally written in Colab as `challenge-3_Andres_Alvear.ipynb`. It is saved with its outputs, so GitHub shows the results and figures without running anything.

**Open it in Colab:** [from this repository](https://colab.research.google.com/github/andriu5/satellite-orbit-explorer/blob/main/notebooks/Satellite_Orbit_Explorer.ipynb) or [the original Colab copy](https://colab.research.google.com/drive/1eS8dOXTkP6BUwUYap-CUI44beqfEbM_l?usp=sharing).

## Stages

| # | Stage | What it does |
|---|---|---|
| 1 | Setup | Libraries, constants (μ = 398,600.4418 km³/s², spherical Earth of 6,378.137 km), folders and the 5 s step |
| 2 | Load GP JSON | Waits for the workshop inputs and extracts them (see below) |
| 3 | Parse elements | GP/OMM fields → mean Kepler elements, with the age of each record (QZS-2 flagged as stale) |
| 4 | Time window | Common UTC window, 2026-11-10 00:00 to 24:00, and why the epoch offset matters |
| 5 | Propagate | Two-body Kepler over a rotating Earth: 17,281 positions per satellite, from inertial to Earth-fixed with GMST |
| 6 | Orbit summary | Period, perigee, apogee, eccentricity, inclination and speed range per satellite |
| 7 | Plots | Ground tracks on a world map and speed over time |
| 8 | KML and report | Google Earth files, a text report and a ZIP with all the outputs |

## Inputs

Stage 2 needs `orbit_workshop_inputs.zip`, provided by the workshop, with three files:

- `orbital_elements.json` and `data_manifest.json`: the CelesTrak GP records of the four satellites, also in [`../data/`](../data/).
- `world_map.txt`: the coastline for the map, course material that is not included in this repository.

In Colab, drag the ZIP into the Files panel (`/content`) when stage 2 says it is waiting; it waits up to 15 minutes. You can also skip the ZIP and put the three files directly in `/content/satellite_orbits/IN/`.

## Outputs

Stage 8 writes five files to `/content/satellite_orbits/OUT/` and packs them into `satellite_orbit_outputs.zip`, which the next cell downloads. The same results are in [`../outputs/`](../outputs/):

- `ground_tracks.png` and `velocity_timeseries.png`
- `orbit_report.txt`
- `orbit_tracks_ecef.kml` (static 3D orbits) and `orbit_animation.kml` (animated, with a time slider in Google Earth)

## Run-all checks

After *Runtime → Restart session and run all*, each stage should show:

- Stage 3: four satellites, record ages up to 23 days, QZS-2 flagged as stale.
- Stage 5: the GMST and Kepler assertions pass, and SES-5 stays between 4° and 6° E.
- Stage 6: Galileo period of 14.08 h.
- Stage 7: both figures shown and saved.
- Stage 8: five files listed and the ZIP created.

## Running it outside Colab

The notebook uses Colab paths. To run it locally with Jupyter, change `BASE_DIR` and `UPLOAD_DIR` in stages 1 and 2 to local folders, and skip the last cell, which uses `google.colab` only to download the ZIP.

## Extras

The [`../extras/`](../extras/) folder has cells to paste after stage 8: the extra challenge 3 (azimuth, elevation and passes seen from the Concón dunes, checked against SGP4) and the 3D and animation visuals used in the README.
