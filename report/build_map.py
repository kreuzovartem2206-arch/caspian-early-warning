"""Build report/caspian_map.html: OpenStreetMap + Sentinel-2 cloudless + our depth calculation.

    python run.py --reuse && python report/build_map.py

Layers (bottom to top): OpenStreetMap tiles, EOX Sentinel-2 cloudless mosaic (year 2018-2024),
our calculation (depth at each field now, in Oct 2028 and in 2036/2046/2056 by scenario).
Leaflet 1.9.4 is inlined; map tiles load from the internet when the page is opened.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"

# Approximate field locations (WGS 84). GEM = Global Energy Monitor wiki, gem.wiki.
COORDS = {
    "grayfer": (45.0628, 48.6108, "Грайфер", "GEM"),
    "filanovsky": (45.0003, 48.5619, "Филановского", "GEM"),
    "korchagin": (44.9519, 48.9165, "Корчагина", "GEM"),
    "kuvykin": (44.4305, 48.9415, "Кувыкина", "GEM, приблизительно"),
    "khvalynskoye": (44.1978, 49.5323, "Хвалынское", "GEM"),
    "kalamkas": (45.5903, 50.1374, "Каламкас-море", "GEM, приблизительно"),
    # KMG: Khazar lies 30 km south-west of Kalamkas-Sea
    "khazar": (45.399, 49.864, "Хазар", "оценка: 30 км к юго-западу от Каламкас-море (КМГ)"),
}
MONTHS = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август",
          "сентябрь", "октябрь", "ноябрь", "декабрь"]


def main():
    risk = pd.read_csv(OUT / "at_risk_objects.csv").set_index("id")
    lt = pd.read_csv(OUT / "longterm_objects.csv").set_index("id")
    meta = json.loads((OUT / "longterm_meta.json").read_text())
    bundle = json.loads((OUT / "dashboard_data.json").read_text())
    month_now = bundle["series"]["month"][-1]
    y, m = month_now.split("-")
    objs = []
    for oid, (lat, lon, short, src) in COORDS.items():
        r, l = risk.loc[oid], lt.loc[oid]
        o = {"id": oid, "object": r.object, "short": short, "lat": lat, "lon": lon, "coord_src": src,
             "status": r.ref_label, "dir": "left" if oid == "filanovsky" else "right", "depth_published_m": str(r.depth_published_m).replace(".", ","),
             "depth_now_m": float(r.depth_now_m), "depth_oct2028_m": float(r.model_depth_oct2028_m),
             "depth_oct2028_p10_m": float(r.model_depth_oct2028_p10_m)}
        for c in l.index:
            if c.startswith(("depth_", "p_below", "year_need")) and c != "depth_ref_m":
                v = l[c]
                o[c] = None if pd.isna(v) else (int(v) if c.startswith("year_") else float(v))
        objs.append(o)
    data = {"objects": objs, "need": 5.0, "setdown_max": 1.17, "lt_start": meta["start_year"],
            "month_now_label": f"{MONTHS[int(m) - 1]} {y} г.",
            "scen": [{"id": s["id"], "label": s["label"]} for s in meta["scenarios"]]}
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    vend = ROOT / "report" / "vendor"
    tpl = (ROOT / "report" / "map_template.html").read_text()
    html = (tpl.replace("__LEAFLET_CSS__", (vend / "leaflet-1.9.4.css").read_text())
               .replace("__LEAFLET_JS__", (vend / "leaflet-1.9.4.js").read_text().replace("</script", "<\\/script"))
               .replace("__DATA__", js))
    (ROOT / "report" / "caspian_map.html").write_text(html)
    print("ok", len(html))


if __name__ == "__main__":
    main()
