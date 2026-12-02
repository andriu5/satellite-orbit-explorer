# =====================================================================
# Extra challenge 3: global vs local frames -> azimuth, elevation, passes
# Paste as one Colab cell after stage 8. Needs from earlier stages:
# elements, tracks, times, COLORS, OUT_DIR, EARTH_RADIUS_KM, STEP_SECONDS,
# and the KML helpers of stage 8 (k, gx, kml_color, new_document, add_placemark, save_kml).
# =====================================================================
import numpy as np

if not tracks or 'new_document' not in globals():
    raise RuntimeError('Missing tracks or KML helpers: run stages 5 to 8 first.')

# Ground station. Default: centre of Maidenhead square FF47fb (Concón dunes, Chile), the public
# site of the ISS SSTV reception. Change it to any place; avoid publishing your home coordinates.
OBSERVER = {'name': 'Concón dunes (FF47fb)', 'lat_deg': -32.948, 'lon_deg': -71.5625, 'h_km': 0.03}
MASK_DEG = 10.0                                  # minimum elevation for a usable pass
LOCAL_UTC_OFFSET_H = -3                          # Chile summer time, only for display
R = EARTH_RADIUS_KM


def lla_to_ecef(lat_deg, lon_deg, r_km):
    """Spherical lat/lon/radius -> Earth-fixed x, y, z [km] (same sphere as stage 5)."""
    lat, lon = np.radians(lat_deg), np.radians(lon_deg)
    return np.array([r_km * np.cos(lat) * np.cos(lon),
                     r_km * np.cos(lat) * np.sin(lon),
                     r_km * np.sin(lat)])


def ecef_to_enu_matrix(lat_deg, lon_deg):
    """Rows = local East, North, Up unit vectors at the observer, written in ECEF."""
    lat, lon = np.radians(lat_deg), np.radians(lon_deg)
    return np.array([[-np.sin(lon),                np.cos(lon),               0.0],
                     [-np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)],
                     [ np.cos(lat) * np.cos(lon),  np.cos(lat) * np.sin(lon), np.sin(lat)]])


def az_el_range(sat_ecef, obs):
    """Azimuth [deg, from North towards East], elevation [deg] and range [km] seen from obs."""
    r_obs = lla_to_ecef(obs['lat_deg'], obs['lon_deg'], R + obs['h_km'])
    rho = sat_ecef - r_obs.reshape(3, -1)                         # 1) line of sight, global (ECEF)
    e, n, u = ecef_to_enu_matrix(obs['lat_deg'], obs['lon_deg']) @ rho   # 2) rotate to local ENU
    rng = np.sqrt(e**2 + n**2 + u**2)
    az = np.degrees(np.arctan2(e, n)) % 360                      # 3) atan2 keeps the quadrant
    el = np.degrees(np.arcsin(u / rng))
    return az, el, rng


# --- Checks with known geometry (no satellite data involved) ---
def _check(lat, lon, sat_lat, sat_lon, sat_alt):
    az, el, _ = az_el_range(lla_to_ecef(sat_lat, sat_lon, R + sat_alt).reshape(3, 1),
                            {'lat_deg': lat, 'lon_deg': lon, 'h_km': 0.0})
    return az[0], el[0]

assert abs(_check(-33, -71, -33, -71, 500)[1] - 90) < 1e-9, 'zenith must give El = 90'
assert abs(_check(0, 5, 0, 5, 35786)[1] - 90) < 1e-9, 'GEO at 5E seen from (0, 5E) must be overhead'
assert abs(_check(10, 20, -10, -160, 500)[1] + 90) < 1e-6, 'antipode must give El = -90'
az_n, _ = _check(0, 0, 10, 0, 35786)                     # due north of the observer
az_e, _ = _check(0, 0, 0, 10, 35786)                     # due east
assert abs(az_n - 0) < 1e-6 and abs(az_e - 90) < 1e-6, 'azimuth must be 0 at North, 90 at East'
az_geo, el_geo = _check(OBSERVER['lat_deg'], OBSERVER['lon_deg'], 0, 5, 35786)
print(f"Checks passed. A GEO satellite at 5° E (like SES-5) seen from {OBSERVER['name']}: "
      f"Az {az_geo:.1f}°, El {el_geo:.1f}°\n")

# --- Azimuth, elevation and range for every satellite and time step ---
looks = []
for el_, track in zip(elements, tracks):
    sat = lla_to_ecef(np.array([p['lat_deg'] for p in track]), np.array([p['lon_deg'] for p in track]),
                      R + np.array([p['alt_km'] for p in track]))
    az, el, rng = az_el_range(sat, OBSERVER)
    looks.append({'az': az, 'el': el, 'range': rng, 'ecef': sat})


def find_passes(el, mask):
    """Index ranges [start, end] where the elevation stays above the mask."""
    above = np.r_[False, el > mask, False]
    edges = np.flatnonzero(np.diff(above.astype(int)))
    return list(zip(edges[::2], edges[1::2] - 1))


def local(t):
    return t + timedelta(hours=LOCAL_UTC_OFFSET_H)


passes = []                                      # one dict per pass, reused by the plots and the KML
print(f"Passes above {MASK_DEG:.0f}° from {OBSERVER['name']} "
      f"(lat {OBSERVER['lat_deg']}, lon {OBSERVER['lon_deg']}), times UTC (local UTC{LOCAL_UTC_OFFSET_H:+d})")
print(f"{'Satellite':<16} {'AOS':>8} {'TCA':>8} {'LOS':>8} {'Dur':>6} {'Max El':>7} {'Az AOS->TCA->LOS':>18} {'Range min':>10}")
for el_, look, color in zip(elements, looks, COLORS):
    for i0, i1 in find_passes(look['el'], MASK_DEG):
        itca = i0 + int(np.argmax(look['el'][i0:i1 + 1]))
        p = {'sat': el_, 'color': color, 'i0': i0, 'i1': i1, 'itca': itca}
        passes.append(p)
        dur = (times[i1] - times[i0]).total_seconds() / 60
        print(f"{el_['name'][:16]:<16} {times[i0]:%H:%M:%S} {times[itca]:%H:%M:%S} {times[i1]:%H:%M:%S} "
              f"{dur:5.1f}m {look['el'][itca]:6.1f}° "
              f"{look['az'][i0]:5.0f}°->{look['az'][itca]:4.0f}°->{look['az'][i1]:4.0f}° "
              f"{look['range'][itca]:8.0f} km   (local {local(times[itca]):%H:%M})")
if not passes:
    print('  no pass above the mask in this window')

# --- Figure: sky plot (polar) and elevation against time ---
fig = plt.figure(figsize=(14, 6))
sky = fig.add_subplot(1, 2, 1, projection='polar')
sky.set_theta_zero_location('N')                 # North up
sky.set_theta_direction(-1)                      # azimuth grows clockwise, as on a compass
sky.set_rlim(0, 90)
sky.set_rticks([0, 30, 60, 80])
sky.set_yticklabels(['90°', '60°', '30°', '10°'])
seen = set()
for p in passes:
    look = looks[elements.index(p['sat'])]
    s = slice(p['i0'], p['i1'] + 1)
    label = p['sat']['name'] if p['sat']['name'] not in seen else None
    seen.add(p['sat']['name'])
    sky.plot(np.radians(look['az'][s]), 90 - look['el'][s], color=p['color'], lw=2, label=label)
    sky.plot(np.radians(look['az'][p['i0']]), 90 - look['el'][p['i0']], 'o', color=p['color'], ms=5)   # AOS
sky.set_title(f"Sky plot from {OBSERVER['name']} (dot = AOS)", pad=18)
sky.legend(loc='lower left', bbox_to_anchor=(-0.15, -0.12), fontsize=8)

ax = fig.add_subplot(1, 2, 2)
for el_, look, color in zip(elements, looks, COLORS):
    ax.plot(times, look['el'], color=color, lw=1, label=el_['name'])
ax.axhline(MASK_DEG, color='0.4', ls='--', lw=1, label=f'mask {MASK_DEG:.0f}°')
ax.set_ylim(0, 90)
ax.set_ylabel('Elevation [deg]')
ax.set_xlabel('Time [UTC]')
ax.set_title('Elevation against time (below 0° = under the horizon)')
ax.grid(alpha=0.3)
ax.legend(fontsize=8, loc='upper right')
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(OUT_DIR / 'sky_plot_passes.png', dpi=200)
plt.show()

# --- Google Earth: satellites in 3D, the station, and the line of sight during each pass ---
KML_STEP_S = 20                                  # one point / one line-of-sight segment every 20 s
every = max(1, KML_STEP_S // STEP_SECONDS)
stamp = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
root, doc = new_document(f"Passes over {OBSERVER['name']}")

# Bigger icons and labels: the stage 8 default (scale 1) is hard to see from thousands of km
for style in doc.findall(k('Style')):
    icon_style = style.find(k('IconStyle'))
    if icon_style is not None:
        scale = ET.Element(k('scale'))
        scale.text = '2.2'
        icon_style.insert(1, scale)                  # KML order: color, scale, Icon
        label = ET.Element(k('LabelStyle'))
        ET.SubElement(label, k('scale')).text = '1.1'
        style.insert(list(style).index(icon_style) + 1, label)   # IconStyle, LabelStyle, LineStyle

look_at = ET.SubElement(doc, k('LookAt'))        # open the file looking at the station from the side
for tag, val in (('longitude', OBSERVER['lon_deg']), ('latitude', OBSERVER['lat_deg']), ('altitude', 0),
                 ('heading', 0), ('tilt', 55), ('range', 4.5e6), ('altitudeMode', 'absolute')):
    ET.SubElement(look_at, k(tag)).text = str(val)

station = ET.SubElement(doc, k('Placemark'))
ET.SubElement(station, k('name')).text = OBSERVER['name']
ET.SubElement(ET.SubElement(station, k('Point')), k('coordinates')).text = \
    f"{OBSERVER['lon_deg']},{OBSERVER['lat_deg']},0"

sats_folder = ET.SubElement(doc, k('Folder'))
ET.SubElement(sats_folder, k('name')).text = 'Satellites (3D, 24 h)'
for el_, track in zip(elements, tracks):
    trk = ET.SubElement(add_placemark(sats_folder, el_), gx('Track'))
    ET.SubElement(trk, k('altitudeMode')).text = 'absolute'
    pts = track[::every]
    for p in pts:
        ET.SubElement(trk, k('when')).text = stamp(p['time'])
    for p in pts:
        ET.SubElement(trk, gx('coord')).text = f"{p['lon_deg']:.5f} {p['lat_deg']:.5f} {p['alt_km'] * 1000:.0f}"

los_folder = ET.SubElement(doc, k('Folder'))
ET.SubElement(los_folder, k('name')).text = f'Line of sight (El > {MASK_DEG:.0f}°)'
station_xyz = f"{OBSERVER['lon_deg']},{OBSERVER['lat_deg']},{OBSERVER['h_km'] * 1000:.0f}"
for p in passes:
    look, track = looks[elements.index(p['sat'])], tracks[elements.index(p['sat'])]
    tca = track[p['itca']]
    folder = ET.SubElement(los_folder, k('Folder'))
    ET.SubElement(folder, k('name')).text = (f"{p['sat']['name']}  {tca['time']:%H:%M} UTC  "
                                             f"max {look['el'][p['itca']]:.0f}°")
    # Arc of the orbit above the mask, in 3D, shown during the whole pass: the satellite flies along it
    arc = add_placemark(folder, p['sat'])
    arc.find(k('name')).text = 'Pass arc (El > mask)'
    span = ET.SubElement(arc, k('TimeSpan'))
    ET.SubElement(span, k('begin')).text = stamp(track[p['i0']]['time'])
    ET.SubElement(span, k('end')).text = stamp(track[p['i1']]['time'])
    line = ET.SubElement(arc, k('LineString'))
    ET.SubElement(line, k('altitudeMode')).text = 'absolute'
    ET.SubElement(line, k('coordinates')).text = ' '.join(
        f"{q['lon_deg']:.5f},{q['lat_deg']:.5f},{q['alt_km'] * 1000:.0f}"
        for q in track[p['i0']:p['i1'] + 1:every] + [track[p['i1']]])
    for i in range(p['i0'], p['i1'] + 1, every):
        t, s = track[i], track[min(i + every, p['i1'])]
        pm = add_placemark(folder, p['sat'])
        pm.find(k('name')).text = f"Az {look['az'][i]:.0f}°  El {look['el'][i]:.0f}°"
        ET.SubElement(pm, k('description')).text = (
            f"{p['sat']['label']}\n{stamp(t['time'])}\nAzimuth {look['az'][i]:.1f}°\n"
            f"Elevation {look['el'][i]:.1f}°\nRange {look['range'][i]:.0f} km")
        span = ET.SubElement(pm, k('TimeSpan'))     # visible only during this 20 s slot
        ET.SubElement(span, k('begin')).text = stamp(t['time'])
        ET.SubElement(span, k('end')).text = stamp(s['time'])
        line = ET.SubElement(pm, k('LineString'))
        ET.SubElement(line, k('altitudeMode')).text = 'absolute'
        ET.SubElement(line, k('coordinates')).text = \
            f"{station_xyz} {t['lon_deg']:.5f},{t['lat_deg']:.5f},{t['alt_km'] * 1000:.0f}"
kml_passes = save_kml(root, 'observer_passes.kml')
print(f'\nSaved {OUT_DIR / "sky_plot_passes.png"} and {kml_passes} ({len(passes)} passes)')
