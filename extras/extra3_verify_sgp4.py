# =====================================================================
# Extra challenge 3, verification: our two-body passes against Skyfield (SGP4 + WGS84)
# Run after extra3_az_el_passes.py. Needs: sats, elements, looks, passes, times, OBSERVER, MASK_DEG.
# In Colab, install Skyfield first in its own cell:   !pip -q install skyfield
# =====================================================================
from skyfield.api import load, wgs84, EarthSatellite

ts = load.timescale()
station = wgs84.latlon(OBSERVER['lat_deg'], OBSERVER['lon_deg'], elevation_m=OBSERVER['h_km'] * 1000)
sf_sats = {rec['NORAD_CAT_ID']: EarthSatellite.from_omm(ts, rec) for rec in sats}   # same GP records

print(f"Same passes with SGP4 (the model the GP elements were fitted for) and a WGS84 observer")
print(f"{'Satellite':<16} {'TCA ours':>9} {'TCA SGP4':>9} {'ΔT [s]':>7} {'El ours':>8} {'El SGP4':>8} {'ΔEl':>6} {'ΔAz':>6}")
for p in passes:
    look = looks[elements.index(p['sat'])]
    sat = sf_sats[p['sat']['norad_id']]
    # search the SGP4 culmination in a window of +-10 min around our pass
    t_a = ts.from_datetime(times[p['i0']] - timedelta(minutes=10))
    t_b = ts.from_datetime(times[p['i1']] + timedelta(minutes=10))
    t_ev, ev = sat.find_events(station, t_a, t_b, altitude_degrees=MASK_DEG)
    tca = [t for t, e in zip(t_ev, ev) if e == 1]
    if not tca:
        print(f"{p['sat']['name'][:16]:<16} {times[p['itca']]:%H:%M:%S}   SGP4 finds no pass above the mask")
        continue
    alt, az, _ = (sat - station).at(tca[0]).altaz()
    dt = (tca[0].utc_datetime() - times[p['itca']]).total_seconds()
    daz = (az.degrees - look['az'][p['itca']] + 180) % 360 - 180
    print(f"{p['sat']['name'][:16]:<16} {times[p['itca']]:%H:%M:%S} {tca[0].utc_strftime('%H:%M:%S'):>9} "
          f"{dt:+7.0f} {look['el'][p['itca']]:7.1f}° {alt.degrees:7.1f}° "
          f"{alt.degrees - look['el'][p['itca']]:+5.1f}° {daz:+5.0f}°")
