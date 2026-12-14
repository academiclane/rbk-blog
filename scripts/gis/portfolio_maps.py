#!/usr/bin/env python3
"""GIS portfolio maps for rasoolbuxkhoso.com (real open data where stated, otherwise labelled method demos)."""
import os
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap, BoundaryNorm, LinearSegmentedColormap
from matplotlib.patches import Patch, FancyArrow
from matplotlib.lines import Line2D
from scipy import ndimage
from shapely.geometry import LineString, Point

D = "/tmp/gisdata"
OUT = "/home/claude/academiclane/rbk-blog/content/gis"
os.makedirs(OUT, exist_ok=True)
for f in ("Poppins-Regular", "Poppins-SemiBold", "Poppins-Bold"):
    fm.fontManager.addfont(f"/home/claude/academiclane/rbk-blog/scripts/fonts/{f}.ttf")
plt.rcParams.update({"font.family": "Poppins", "font.size": 11, "axes.titleweight": "bold"})
NAVY, SKY, INK = "#082f49", "#38bdf8", "#111827"
prov = gpd.read_file(f"{D}/limits_IT_provinces.geojson").to_crs(32632)
mun = gpd.read_file(f"{D}/limits_IT_municipalities.geojson").to_crs(32632)
pie = prov[prov.reg_name == "Piemonte"]
to = mun[mun.prov_name == "Torino"]


def frame(title, sub, note, figsize=(12, 9)):
    fig = plt.figure(figsize=figsize, dpi=150)
    fig.patch.set_facecolor("white")
    fig.text(0.04, 0.955, title, fontsize=22, fontweight="bold", color=NAVY)
    fig.text(0.04, 0.918, sub, fontsize=12.5, color="#4b5563")
    fig.text(0.04, 0.048, note, fontsize=8.5, color="#6b7280")
    fig.text(0.04, 0.02, "Rasool Bux Khoso · GIS & environmental analysis · rasoolbuxkhoso.com", fontsize=8.5,
             color=NAVY, ha="left", fontweight="bold")
    return fig


def north(ax, x=0.95, y=0.12):
    ax.annotate("N", xy=(x, y + 0.07), xytext=(x, y), xycoords="axes fraction", ha="center", va="center",
                fontsize=13, fontweight="bold", color=INK, arrowprops=dict(arrowstyle="-|>", lw=2, color=INK))


def scalebar(ax, km, x0=0.05, y0=0.05):
    xl = ax.get_xlim(); yl = ax.get_ylim()
    L = km * 1000
    x = xl[0] + (xl[1] - xl[0]) * x0
    y = yl[0] + (yl[1] - yl[0]) * y0
    ax.plot([x, x + L / 2], [y, y], color=INK, lw=5, solid_capstyle="butt")
    ax.plot([x + L / 2, x + L], [y, y], color="white", lw=5, solid_capstyle="butt", path_effects=None)
    ax.plot([x, x + L], [y, y], color=INK, lw=0.8)
    ax.text(x, y + (yl[1] - yl[0]) * 0.015, "0", fontsize=8, ha="center")
    ax.text(x + L, y + (yl[1] - yl[0]) * 0.015, f"{km} km", fontsize=8, ha="center")


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png", dpi=150, facecolor="white")
    plt.close(fig)
    from PIL import Image
    Image.open(f"{OUT}/{name}.png").convert("RGB").save(f"{OUT}/{name}.jpg", quality=86, optimize=True)
    os.remove(f"{OUT}/{name}.png")
    print("saved", name)


# 1. Global CO2 per capita (real data)
def co2_map():
    w = gpd.read_file(f"{D}/ne_50m_admin_0_countries.geojson")
    c = pd.read_csv(f"{D}/owid-co2-data.csv", usecols=["iso_code", "year", "co2_per_capita"]).dropna()
    y = int(c.year.max())
    c = c[c.year == y]
    w["iso"] = w["ISO_A3"].where(w["ISO_A3"] != "-99", w["ADM0_A3"])
    w = w.merge(c, left_on="iso", right_on="iso_code", how="left").to_crs("ESRI:54030")
    w = w[w["CONTINENT"] != "Antarctica"]
    fig = frame(f"CO2 emissions per person, {y}", "Fossil CO2 (tonnes per person) by country: the kind of map used in ESG and climate-risk reports",
                f"Data: Our World in Data CO2 dataset (Global Carbon Project), Natural Earth boundaries. Robinson projection. Grey = no data.")
    ax = fig.add_axes([0.02, 0.08, 0.96, 0.8]); ax.set_axis_off()
    bins = [0, 1, 2.5, 5, 7.5, 10, 15, 60]
    cmap = ListedColormap(["#fff7ec", "#fee8c8", "#fdbb84", "#fc8d59", "#ef6548", "#d7301f", "#990000"])
    norm = BoundaryNorm(bins, cmap.N)
    w[w.co2_per_capita.isna()].plot(ax=ax, color="#e5e7eb", edgecolor="white", lw=0.3)
    w.dropna(subset=["co2_per_capita"]).plot(ax=ax, column="co2_per_capita", cmap=cmap, norm=norm, edgecolor="white", lw=0.3)
    labels = ["< 1", "1–2.5", "2.5–5", "5–7.5", "7.5–10", "10–15", "> 15"]
    ax.legend(handles=[Patch(color=cmap(i), label=l) for i, l in enumerate(labels)], title="t CO2 / person", loc="lower left",
              frameon=False, ncol=1, fontsize=9, title_fontsize=10)
    save(fig, "gis-global-co2-per-capita")


# 2. EIA receptor screening around a project site (real municipal boundaries)
def eia_buffer():
    site = gpd.GeoSeries([Point(7.62, 45.02)], crs=4326).to_crs(32632)
    rings = [(2000, "#b91c1c"), (5000, "#f97316"), (10000, "#facc15")]
    area = to.cx[site.x[0] - 22000:site.x[0] + 22000, site.y[0] - 22000:site.y[0] + 22000]
    fig = frame("EIA screening: municipalities within 2, 5 and 10 km of a project site",
                "Buffer analysis to list affected municipalities and receptors for scoping, consultation and baseline surveys",
                "Boundaries: ISTAT via openpolis/geojson-italy. Site location is illustrative. UTM 32N (EPSG:32632).")
    ax = fig.add_axes([0.04, 0.08, 0.6, 0.8]); ax.set_axis_off()
    area.plot(ax=ax, color="#f3f4f6", edgecolor="#9ca3af", lw=0.6)
    counts = {}
    for dist, col in reversed(rings):
        b = site.buffer(dist)
        gpd.GeoSeries(b).plot(ax=ax, facecolor=col, alpha=0.18, edgecolor=col, lw=1.6)
        counts[dist] = area[area.intersects(b.iloc[0])]
    hit = counts[5000]
    hit.plot(ax=ax, facecolor="none", edgecolor=NAVY, lw=1.4)
    site.plot(ax=ax, color=NAVY, markersize=90, marker="*", zorder=5)
    ax.set_xlim(site.x[0] - 16000, site.x[0] + 16000); ax.set_ylim(site.y[0] - 13000, site.y[0] + 13000)
    north(ax); scalebar(ax, 5)
    ax.legend(handles=[Line2D([], [], marker="*", color=NAVY, lw=0, markersize=14, label="Project site")] +
              [Patch(facecolor=c, alpha=0.35, edgecolor=c, label=f"{d // 1000} km buffer") for d, c in rings],
              loc="upper left", frameon=True, fontsize=9)
    tx = fig.add_axes([0.66, 0.1, 0.31, 0.76]); tx.set_axis_off()
    tx.text(0, 1, "Municipalities in each zone", fontsize=14, fontweight="bold", color=NAVY, va="top")
    y = 0.93
    for dist, col in rings:
        names = sorted(counts[dist].name.tolist())
        tx.text(0, y, f"Within {dist // 1000} km: {len(names)}", fontsize=11.5, fontweight="bold", color=col, va="top")
        y -= 0.045
        if dist < 10000:
            for n in names[:9]:
                tx.text(0.03, y, "• " + n, fontsize=9.5, va="top"); y -= 0.033
        y -= 0.02
    tx.text(0, y - 0.02, "Outputs: receptor table, consultation list,\nbaseline survey extent, scoping map.", fontsize=9.5, color="#4b5563", va="top")
    save(fig, "gis-eia-buffer-screening")


def synth_dem(shape, seed=4):
    rng = np.random.default_rng(seed)
    z = np.zeros(shape)
    for s, a in ((64, 900), (24, 300), (8, 80), (3, 20)):
        n = rng.normal(size=shape)
        z += ndimage.gaussian_filter(n, s) * a / (ndimage.gaussian_filter(n, s).std() + 1e-9)
    y = np.linspace(0, 1, shape[0])[:, None]
    z += 1400 * y ** 1.6
    return z - z.min() + 180


# 3. Site suitability (weighted overlay, synthetic criteria inside a real boundary)
def suitability():
    geom = pie.dissolve().geometry.iloc[0]
    minx, miny, maxx, maxy = geom.bounds
    res = 1000
    nx, ny = int((maxx - minx) / res), int((maxy - miny) / res)
    dem = synth_dem((ny, nx), seed=7)[::-1]
    slope = np.degrees(np.arctan(np.hypot(*np.gradient(dem, res))))
    rng = np.random.default_rng(3)
    grid = ndimage.gaussian_filter(rng.random((ny, nx)), 18)
    dist_grid = ndimage.distance_transform_edt(grid < np.quantile(grid, 0.93)) * res / 1000
    protected = ndimage.gaussian_filter(rng.random((ny, nx)), 10) > 0.515
    s_slope = np.clip(1 - slope / 15, 0, 1)
    s_grid = np.clip(1 - dist_grid / 25, 0, 1)
    s_elev = np.clip(1 - (dem - 300) / 1200, 0, 1)
    score = 0.4 * s_slope + 0.35 * s_grid + 0.25 * s_elev
    score[protected] = np.nan
    xs = minx + (np.arange(nx) + 0.5) * res
    ys = maxy - (np.arange(ny) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    from shapely import contains_xy
    inside = contains_xy(geom, X, Y)
    score[~inside] = np.nan
    fig = frame("Solar PV site suitability: weighted overlay",
                "Slope (40%), distance to grid (35%) and elevation (25%) combined; protected areas excluded",
                "Method demonstration: criteria layers are synthetic; boundary is the real Piedmont region (ISTAT). Real projects use DEM, grid, land cover and constraint data.")
    ax = fig.add_axes([0.03, 0.08, 0.62, 0.8]); ax.set_axis_off()
    cmap = LinearSegmentedColormap.from_list("s", ["#7f1d1d", "#f97316", "#facc15", "#84cc16", "#15803d"])
    im = ax.imshow(score, extent=(minx, minx + nx * res, maxy - ny * res, maxy), cmap=cmap, vmin=np.nanpercentile(score, 3), vmax=np.nanpercentile(score, 98))
    pm = np.where(protected & inside, 1, np.nan)
    ax.imshow(pm, extent=(minx, minx + nx * res, maxy - ny * res, maxy), cmap=ListedColormap(["#9ca3af"]), alpha=0.85)
    pie.boundary.plot(ax=ax, color="white", lw=0.8); gpd.GeoSeries([geom]).boundary.plot(ax=ax, color=INK, lw=1.2)
    north(ax); scalebar(ax, 50)
    cb = fig.add_axes([0.08, 0.13, 0.25, 0.018]); c = fig.colorbar(im, cax=cb, orientation="horizontal")
    c.set_ticks([im.norm.vmin, im.norm.vmax]); c.set_ticklabels(["Low", "High"]); c.set_label("Suitability score", fontsize=9)
    tx = fig.add_axes([0.67, 0.12, 0.3, 0.72]); tx.set_axis_off()
    rows = [("Slope", "40%", "< 15° best"), ("Grid distance", "35%", "< 25 km"), ("Elevation", "25%", "lower is better"), ("Protected areas", "—", "excluded")]
    tx.text(0, 1, "Criteria and weights", fontsize=14, fontweight="bold", color=NAVY, va="top")
    for i, (a, b, c_) in enumerate(rows):
        yy = 0.9 - i * 0.09
        tx.add_patch(plt.Rectangle((0, yy - 0.05), 1, 0.075, color="#f1f5f9", transform=tx.transAxes))
        tx.text(0.03, yy - 0.012, a, fontsize=11, fontweight="bold", va="center"); tx.text(0.62, yy - 0.012, b, fontsize=11, va="center", color=NAVY)
        tx.text(0.76, yy - 0.012, c_, fontsize=8.5, va="center", color="#4b5563")
    best = np.nanquantile(score, 0.95)
    share = np.nanmean(score >= best) * 100
    tx.text(0, 0.42, "Outputs", fontsize=14, fontweight="bold", color=NAVY, va="top")
    for i, l in enumerate(["Ranked candidate zones (top 5% shown dark green)", "Constraint map for permitting", "Area statistics per municipality", "Shortlist for field visits"]):
        tx.text(0, 0.35 - i * 0.06, "• " + l, fontsize=10, va="top")
    save(fig, "gis-solar-site-suitability")


# 4. Flood / landslide susceptibility from terrain (synthetic DEM)
def hazard():
    n = 420
    dem = synth_dem((n, n), seed=11)
    res = 30
    gy, gx = np.gradient(dem, res)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    # simple flow accumulation proxy: smoothed inverted elevation + low slope
    low = ndimage.gaussian_filter(dem, 6)
    twi = np.log((ndimage.uniform_filter((low.max() - low), 25) + 1) / (np.tan(np.radians(slope)) + 0.01))
    flood = np.digitize(twi, np.quantile(twi, [0.6, 0.8, 0.92]))
    lm = slope * (1 + 0.002 * (dem - dem.min()))
    land = np.digitize(lm, np.quantile(lm, [0.55, 0.78, 0.92]))
    from matplotlib.colors import LightSource
    hs = LightSource(azdeg=315, altdeg=40).hillshade(dem, vert_exag=2, dx=res, dy=res)
    fig = frame("Flood and landslide susceptibility from terrain analysis",
                "Topographic wetness and slope derived from a DEM, classified for screening of infrastructure corridors",
                "Method demonstration on synthetic terrain (12.6 × 12.6 km, 30 m cells). Real studies use national DEMs (e.g. TINITALY, SRTM), rainfall, geology and inventory data.")
    for k, (arr, title, cols) in enumerate(((flood, "Flood susceptibility", ["#e0f2fe", "#7dd3fc", "#0284c7", "#0c4a6e"]),
                                            (land, "Landslide susceptibility", ["#fef9c3", "#fdba74", "#ea580c", "#7f1d1d"]))):
        ax = fig.add_axes([0.04 + k * 0.48, 0.12, 0.44, 0.72]); ax.set_axis_off()
        ax.imshow(hs, cmap="gray", alpha=1)
        ax.imshow(arr, cmap=ListedColormap(cols), alpha=0.62, vmin=0, vmax=3)
        ax.set_title(title, fontsize=15, color=NAVY, loc="left")
        ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(cols, ["Low", "Moderate", "High", "Very high"])],
                  loc="lower right", fontsize=8.5, framealpha=0.9)
    save(fig, "gis-flood-landslide-susceptibility")


# 5. Pipeline / power line route corridor (real municipalities)
def corridor():
    pts = [(7.38, 45.18), (7.52, 45.12), (7.66, 45.09), (7.79, 45.02), (7.93, 44.98)]
    line = gpd.GeoSeries([LineString(pts)], crs=4326).to_crs(32632)
    c1, c2 = line.buffer(500), line.buffer(2000)
    area = to[to.intersects(c2.iloc[0].buffer(9000))]
    crossed = to[to.intersects(line.iloc[0])].copy()
    crossed["km"] = crossed.geometry.intersection(line.iloc[0]).length / 1000
    fig = frame("Route corridor analysis for a linear project",
                "Municipalities crossed, length per municipality and 500 m / 2 km study corridors for a pipeline or power line",
                "Boundaries: ISTAT via openpolis/geojson-italy. Route is illustrative. UTM 32N.")
    ax = fig.add_axes([0.03, 0.08, 0.62, 0.8]); ax.set_axis_off()
    area.plot(ax=ax, color="#f8fafc", edgecolor="#cbd5e1", lw=0.6)
    crossed.plot(ax=ax, color="#e0f2fe", edgecolor="#0284c7", lw=0.9)
    gpd.GeoSeries(c2).plot(ax=ax, color=SKY, alpha=0.18)
    gpd.GeoSeries(c1).plot(ax=ax, color="#0284c7", alpha=0.35)
    line.plot(ax=ax, color=NAVY, lw=2.6)
    b = line.total_bounds
    ax.set_xlim(b[0] - 6000, b[2] + 6000); ax.set_ylim(b[1] - 9000, b[3] + 9000)
    north(ax); scalebar(ax, 5)
    ax.legend(handles=[Line2D([], [], color=NAVY, lw=3, label="Proposed route"), Patch(color="#0284c7", alpha=0.45, label="500 m corridor"),
                       Patch(color=SKY, alpha=0.3, label="2 km study area"), Patch(facecolor="#e0f2fe", edgecolor="#0284c7", label="Municipality crossed")],
              loc="upper right", fontsize=9)
    tx = fig.add_axes([0.67, 0.1, 0.3, 0.76]); tx.set_axis_off()
    tx.text(0, 1, f"Route length: {line.length.iloc[0] / 1000:.1f} km", fontsize=14, fontweight="bold", color=NAVY, va="top")
    tx.text(0, 0.93, "Length by municipality", fontsize=11.5, fontweight="bold", va="top")
    yy = 0.87
    for _, r in crossed.sort_values("km", ascending=False).head(12).iterrows():
        tx.text(0, yy, r["name"], fontsize=10, va="top"); tx.text(0.95, yy, f"{r['km']:.1f} km", fontsize=10, va="top", ha="right")
        yy -= 0.045
    tx.text(0, yy - 0.03, "Used for: permitting authorities list,\nlandowner and stakeholder mapping,\nbaseline survey planning.", fontsize=9.5, color="#4b5563", va="top")
    save(fig, "gis-route-corridor")


# 6. Biodiversity / TNFD location screening (synthetic sensitive areas, real region)
def biodiversity():
    geom = pie.dissolve().geometry.iloc[0]
    rng = np.random.default_rng(21)
    minx, miny, maxx, maxy = geom.bounds
    areas = []
    for i in range(16):
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if geom.contains(p):
            areas.append(p.buffer(rng.uniform(3000, 11000)).intersection(geom))
    sens = gpd.GeoSeries(areas, crs=32632)
    sites = gpd.GeoDataFrame(geometry=[Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy)) for _ in range(30)], crs=32632)
    sites = sites[sites.within(geom)].head(6).reset_index(drop=True)
    extra = [sens.iloc[0].centroid, Point(sens.iloc[1].centroid.x + 9000, sens.iloc[1].centroid.y)]
    sites = gpd.GeoDataFrame(geometry=list(sites.geometry) + extra, crs=32632)
    sites["site"] = [f"Site {c}" for c in "ABCDEFGH"[:len(sites)]]
    sites["dist_km"] = sites.geometry.apply(lambda g: sens.distance(g).min() / 1000)
    sites["flag"] = pd.cut(sites.dist_km, [-1, 0.001, 5, 999], labels=["Inside", "< 5 km", "> 5 km"])
    col = {"Inside": "#b91c1c", "< 5 km": "#f59e0b", "> 5 km": "#16a34a"}
    fig = frame("Nature-related screening of operating sites (TNFD LEAP: Locate)",
                "Which sites lie in or near sensitive biodiversity areas? Proximity analysis for TNFD and ESRS E4 disclosures",
                "Method demonstration: sensitive areas and site locations are synthetic; boundary is the real Piedmont region. Real work uses WDPA, Natura 2000 and KBA data.")
    ax = fig.add_axes([0.03, 0.08, 0.62, 0.8]); ax.set_axis_off()
    gpd.GeoSeries([geom]).plot(ax=ax, color="#f8fafc", edgecolor=INK, lw=1)
    pie.boundary.plot(ax=ax, color="#cbd5e1", lw=0.6)
    sens.buffer(5000).plot(ax=ax, color="#bbf7d0", alpha=0.5)
    sens.plot(ax=ax, color="#15803d", alpha=0.75)
    for f_, c in col.items():
        s = sites[sites.flag == f_]
        if len(s):
            s.plot(ax=ax, color=c, markersize=80, edgecolor="white", zorder=5)
    for _, r in sites.iterrows():
        ax.annotate(r["site"], (r.geometry.x, r.geometry.y), xytext=(6, 6), textcoords="offset points", fontsize=8.5, fontweight="bold")
    north(ax, x=0.9, y=0.82); scalebar(ax, 50)
    ax.legend(handles=[Patch(color="#15803d", alpha=0.75, label="Sensitive area"), Patch(color="#bbf7d0", label="5 km zone")] +
              [Line2D([], [], marker="o", color=c, lw=0, markersize=9, label=f"Site {k.lower()}") for k, c in col.items()],
              loc="lower right", fontsize=8.5)
    tx = fig.add_axes([0.67, 0.12, 0.3, 0.72]); tx.set_axis_off()
    tx.text(0, 1, "Site screening table", fontsize=14, fontweight="bold", color=NAVY, va="top")
    for i, r in sites.sort_values("dist_km").iterrows():
        pass
    yy = 0.92
    for _, r in sites.sort_values("dist_km").iterrows():
        tx.text(0, yy, r["site"], fontsize=10.5, va="top", fontweight="bold")
        tx.text(0.42, yy, f"{r['dist_km']:.1f} km", fontsize=10.5, va="top")
        tx.text(0.72, yy, str(r["flag"]), fontsize=10.5, va="top", color=col[str(r["flag"])], fontweight="bold")
        yy -= 0.055
    tx.text(0, yy - 0.03, "Feeds: TNFD Locate step, ESRS E4\nmateriality, site action plans.", fontsize=9.5, color="#4b5563", va="top")
    save(fig, "gis-biodiversity-screening")


if __name__ == "__main__":
    co2_map(); eia_buffer(); suitability(); hazard(); corridor(); biodiversity()
