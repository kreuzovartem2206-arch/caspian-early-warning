"""Build report/object_<id>.html: a one-object monitoring card on a map.

    python run.py --reuse && python report/build_object_map.py [object_id]   (default: grayfer)

Map: OpenStreetMap, Sentinel-2 cloudless mosaic clipped to the area of interest, our calculation
(depth at the field and its status) on top. A time slider runs over observed months (2018-2026),
the 24-month forecast (Nov 2026 - Oct 2028) and the 30-year outlook (2029-2056, by scenario).
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
sys.path.insert(0, str(ROOT / "report"))
from build_map import COORDS  # noqa: E402

# Related infrastructure drawn for context (sources in the page).
CONTEXT = {
    "grayfer": {"link": "filanovsky", "link_label": "Трубопроводы к МЛСП-2 Филановского, ~8,5 км"},
    "filanovsky": {"link": "grayfer", "link_label": "Трубопроводы к Грайферу, ~8,5 км"},
}


def main(oid="grayfer"):
    risk = pd.read_csv(OUT / "at_risk_objects.csv").set_index("id").loc[oid]
    lt_obj = pd.read_csv(OUT / "longterm_objects.csv").set_index("id").loc[oid]
    meta = json.loads((OUT / "longterm_meta.json").read_text())
    bundle = json.loads((OUT / "dashboard_data.json").read_text())
    fc = pd.read_csv(OUT / "forecast_now.csv")
    lv = pd.read_csv(OUT / "longterm_levels.csv")

    tl = [{"t": m, "k": "obs", "lv": round(v, 3)}
          for m, v in zip(bundle["series"]["month"], bundle["series"]["level"]) if m >= "2018-01"]
    tl += [{"t": r.target, "k": "fc", "lv": r.forecast, "lo": r.pi_lo, "hi": r.pi_hi} for r in fc.itertuples()]
    sc_ids = [s["id"] for s in meta["scenarios"]]
    for r in lv[lv.year > meta["start_year"]].itertuples():
        e = {"t": str(r.year), "k": "lt", "p50": round(r.stoch_p50, 3), "p10": round(r.stoch_p10, 3), "p90": round(r.stoch_p90, 3)}
        e.update({s: round(getattr(r, s), 3) for s in sc_ids})
        tl.append(e)

    lat, lon, short, src = COORDS[oid]
    ctx = CONTEXT.get(oid)
    data = {
        "id": oid, "name": risk.object, "short": short, "lat": lat, "lon": lon, "coord_src": src,
        "status": risk.ref_label, "depth_ref": float(lt_obj.depth_ref_m), "depth_published": str(risk.depth_published_m).replace(".", ","),
        "depth_source": risk.depth_source, "datum": -28.0, "need": 5.0, "setdown": 1.17,
        "ref_year": int(risk.ref_year), "depth_at_ref": float(risk.depth_at_ref_m),
        "years_need": {k: (None if pd.isna(lt_obj[f"year_need_{k}"]) else int(lt_obj[f"year_need_{k}"])) for k in ["stoch"] + sc_ids},
        "years_dry": {k: (None if pd.isna(lt_obj[f"year_dry_{k}"]) else int(lt_obj[f"year_dry_{k}"])) for k in ["stoch"] + sc_ids},
        "lt_start": meta["start_year"],
        "scen": [{"id": s["id"], "label": s["label"]} for s in meta["scenarios"]],
        "tl": tl,
        "link": None if not ctx else {"lat": COORDS[ctx["link"]][0], "lon": COORDS[ctx["link"]][1],
                                      "name": COORDS[ctx["link"]][2], "label": ctx["link_label"]},
    }
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    vend = ROOT / "report" / "vendor"
    tpl = (ROOT / "report" / "object_map_template.html").read_text()
    html = (tpl.replace("__LEAFLET_CSS__", (vend / "leaflet-1.9.4.css").read_text())
               .replace("__LEAFLET_JS__", (vend / "leaflet-1.9.4.js").read_text().replace("</script", "<\\/script"))
               .replace("__DATA__", js))
    out = ROOT / "report" / f"object_{oid}.html"
    out.write_text(html)
    print("ok", out, len(tl), "time steps")


if __name__ == "__main__":
    main(*sys.argv[1:])
