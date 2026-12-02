# =====================================================================
# Extra: 3D Earth-fixed orbits + animated ground tracks (README visuals)
# Needs from earlier stages: elements, tracks, COLORS, coastline, times, OUT_DIR,
# EARTH_RADIUS_KM. Paste as one Colab cell after stage 8.
# =====================================================================
import shutil
import numpy as np
from matplotlib import animation

if not tracks or not coastline:
    raise RuntimeError('Missing tracks or coastline: run stages 5 to 7 first.')

BG = '#05070d'                                   # near-black space background
R = EARTH_RADIUS_KM


def lla_to_xyz(lat_deg, lon_deg, r_km):
    """Spherical lat/lon/radius -> Earth-fixed x, y, z [km]."""
    lat, lon = np.radians(lat_deg), np.radians(lon_deg)
    return np.array([r_km * np.cos(lat) * np.cos(lon),
                     r_km * np.cos(lat) * np.sin(lon),
                     r_km * np.sin(lat)])


# ---------------------------------------------------------------------
# 1) 3D view in Earth-fixed axes, with simple hidden-line removal
# ---------------------------------------------------------------------
ELEV, AZIM = 20, 40                              # camera direction (deg)
v = np.array([np.cos(np.radians(ELEV)) * np.cos(np.radians(AZIM)),
              np.cos(np.radians(ELEV)) * np.sin(np.radians(AZIM)),
              np.sin(np.radians(ELEV))])         # unit vector towards the viewer


def hide_behind_earth(xyz):
    """Set to NaN the points the Earth hides (behind the globe, inside its silhouette)."""
    along = v @ xyz                              # distance along the line of sight
    across = np.linalg.norm(xyz - np.outer(v, along), axis=0)
    hidden = (along < 0) & (across < R)
    out = xyz.copy()
    out[:, hidden] = np.nan                      # NaN breaks the line, no false segments
    return out


def to_inertial(xyz, theta):
    """Earth-fixed -> inertial: rotate by +theta about z (inverse of stage 5, step 5)."""
    c, s = np.cos(theta), np.sin(theta)
    return np.array([c * xyz[0] - s * xyz[1], s * xyz[0] + c * xyz[1], xyz[2]])


theta0 = gmst_rad(times[0])                      # Earth drawn as oriented at the window start


fig = plt.figure(figsize=(10, 10), facecolor=BG)
ax = fig.add_subplot(projection='3d', facecolor=BG, computed_zorder=False)

# Earth: shaded sphere (light from the viewer's upper left)
u, w = np.meshgrid(np.linspace(0, 2 * np.pi, 120), np.linspace(-np.pi / 2, np.pi / 2, 60))
ex, ey, ez = R * np.cos(w) * np.cos(u), R * np.cos(w) * np.sin(u), R * np.sin(w)
light = np.array([v[0] - 0.5 * v[1], v[1] + 0.5 * v[0], v[2] + 0.4])
light /= np.linalg.norm(light)
shade = np.clip((ex * light[0] + ey * light[1] + ez * light[2]) / R, 0, 1)
earth_rgb = np.stack([0.05 + 0.15 * shade, 0.15 + 0.35 * shade, 0.35 + 0.55 * shade], axis=-1)
ax.plot_surface(ex, ey, ez, facecolors=earth_rgb, linewidth=0, antialiased=False, shade=False)

# Coastlines on the visible hemisphere only
for seg in coastline:
    lon, lat = np.array(seg).T
    xyz = to_inertial(lla_to_xyz(lat, lon, R * 1.003), theta0)
    xyz[:, (v @ xyz) < 0] = np.nan
    ax.plot(*xyz, color='#c9d6e3', linewidth=0.5, alpha=0.8)

# Orbits in inertial axes (each one a clean ring), hidden where the Earth blocks them
for el, track, color in zip(elements, tracks, COLORS):
    lat = np.array([p['lat_deg'] for p in track])
    lon = np.array([p['lon_deg'] for p in track])
    alt = np.array([p['alt_km'] for p in track])
    theta = np.array([gmst_rad(p['time']) for p in track])
    xyz = hide_behind_earth(to_inertial(lla_to_xyz(lat, lon, R + alt), theta))
    ax.plot(*xyz, color=color, linewidth=1.6, label=el['label'])
    ax.scatter(*xyz[:, :1], s=40, color=color, edgecolor='white', linewidth=0.8)   # position at t0

lim = 0.62 * max(R + max(p['alt_km'] for p in t) for t in tracks)
ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
ax.set_box_aspect((1, 1, 1))
ax.view_init(elev=ELEV, azim=AZIM)
ax.set_axis_off()
leg = ax.legend(loc='lower left', frameon=False, fontsize=10, labelcolor='white')
fig.text(0.5, 0.94, 'Four orbit regimes: LEO · MEO · GEO · IGSO',
         color='white', ha='center', fontsize=15, weight='bold')
fig.text(0.5, 0.915, f'{times[0]:%d %b %Y} 00:00–24:00 UTC · two-body Kepler from CelesTrak GP data',
         color='#9fb3c8', ha='center', fontsize=10)
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig(OUT_DIR / 'orbits_3d.png', dpi=160, facecolor=BG)
plt.show()

# ---------------------------------------------------------------------
# 2) Animated ground tracks (10 min per frame), MP4 if ffmpeg exists, else GIF
# ---------------------------------------------------------------------
FRAME_S = 600
every = FRAME_S // STEP_SECONDS
frames = range(0, len(times), every)

fig, ax = plt.subplots(figsize=(12, 6.4), facecolor=BG)
ax.set_facecolor(BG)
for seg in coastline:
    xs, ys = zip(*seg)
    ax.plot(xs, ys, color='#3b4a5c', linewidth=0.6)
lons = [np.array([p['lon_deg'] for p in t]) for t in tracks]
lats = [np.array([p['lat_deg'] for p in t]) for t in tracks]
trails = [ax.scatter([], [], s=1.5, color=c) for c in COLORS[:len(tracks)]]
heads = [ax.scatter([], [], s=90, color=c, edgecolor='white', linewidth=1.2, zorder=3, label=el['label'])
         for c, el in zip(COLORS, elements)]
clock = ax.text(0.99, 0.02, '', transform=ax.transAxes, ha='right', color='white', fontsize=12, family='monospace')
ax.set_xlim(-180, 180); ax.set_ylim(-90, 90)
ax.set_xticks([]); ax.set_yticks([])
for spine in ax.spines.values():
    spine.set_visible(False)
ax.legend(loc='lower left', frameon=False, fontsize=9, labelcolor='white', markerscale=0.6)
ax.set_title('Ground tracks over 24 h · LEO · MEO · GEO · IGSO', color='white', fontsize=14, weight='bold')
fig.tight_layout()


def draw(k):
    for trail, head, lo, la in zip(trails, heads, lons, lats):
        trail.set_offsets(np.c_[lo[:k + 1], la[:k + 1]])   # everything flown so far
        head.set_offsets([[lo[k], la[k]]])                 # current position
    clock.set_text(f'{times[k]:%Y-%m-%d %H:%M} UTC')
    return trails + heads + [clock]


anim = animation.FuncAnimation(fig, draw, frames=frames, interval=80, blit=False)
if shutil.which('ffmpeg'):
    anim_path = OUT_DIR / 'ground_tracks_animation.mp4'
    anim.save(anim_path, writer=animation.FFMpegWriter(fps=12, bitrate=2500), dpi=120, savefig_kwargs={'facecolor': BG})
else:
    anim_path = OUT_DIR / 'ground_tracks_animation.gif'
    anim.save(anim_path, writer=animation.PillowWriter(fps=12), dpi=90, savefig_kwargs={'facecolor': BG})
plt.close(fig)
print('Saved:', OUT_DIR / 'orbits_3d.png', 'and', anim_path)
