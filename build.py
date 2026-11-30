"""每周更新：python3 build.py → 生成 AIGC周度转化监测看板.html 和 index.html（单文件，可直接分享）"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
SRC = HERE.parent / "261109-AIGC转化下降分析"
TREND = SRC / "261109-全站转化大数-看趋势.xlsx"
AGE = SRC / "261110-AIGC分发布天数每日表现.xlsx"
NEW_BUCKETS = ["0天", "1天", "2-3天", "4-7天"]
OLD_BUCKETS = ["8-14天", "15-30天", "31-90天", "90天+"]


def load():
    d = pd.read_excel(TREND)
    d["日期"] = pd.to_datetime(d["日期"])
    x = pd.ExcelFile(AGE)
    ex, qb = x.parse("曝光万"), x.parse("千曝时长分钟")
    ex["dt"], qb["dt"] = pd.to_datetime(ex["dt"]), pd.to_datetime(qb["dt"])
    fresh = pd.DataFrame({
        "日期": ex["dt"],
        "ne": ex[NEW_BUCKETS].sum(axis=1) * 1e4,
        "nd": (ex[NEW_BUCKETS] * qb[NEW_BUCKETS]).sum(axis=1) * 10,
        "oe": ex[OLD_BUCKETS].sum(axis=1) * 1e4,
        "od": (ex[OLD_BUCKETS] * qb[OLD_BUCKETS]).sum(axis=1) * 10,
    })
    d = d.merge(fresh, on="日期", how="inner")
    d["SE"] = d["AIGC曝光"] / d["AIGC曝光占比"]
    d["wk"] = d["日期"] - pd.to_timedelta(d["日期"].dt.weekday, unit="D")
    return d


def channels(x, p):
    e, c, t = x[p + "曝光"].sum(), x[p + "点击"].sum(), x[p + "时长_分钟"].sum()
    se, sc, st = x[p + "首页曝光"].sum(), x[p + "首页点击"].sum(), x[p + "首页时长_分钟"].sum()
    qe, qc, qt = x[p + "搜索曝光"].sum(), x[p + "搜索点击"].sum(), x[p + "搜索时长_分钟"].sum()
    return [
        [int(se), int(sc), round(st)],
        [int(qe), int(qc), round(qt)],
        [int(e - se - qe), int(c - sc - qc), round(t - st - qt)],
    ]


def weekly(d):
    out = []
    for wk, x in d.groupby("wk"):
        if len(x) < 7:
            continue
        out.append({
            "w": f"{wk:%m/%d}–{wk + pd.Timedelta(days=6):%m/%d}",
            "SE": int(x["SE"].sum()),
            "A": {"pub": int(x["AIGC发布量"].sum()), "arts": int(x["AIGC有曝光文章数"].mean()), "ch": channels(x, "AIGC")},
            "U": {"pub": int(x["UGC发布量"].sum()), "arts": int(x["UGC有曝光文章数"].mean()), "ch": channels(x, "UGC")},
            "N": [int(x["ne"].sum()), round(x["nd"].sum()), int(x["oe"].sum()), round(x["od"].sum())],
        })
    return out


def main():
    data = weekly(load())
    html = (HERE / "template.html").read_text(encoding="utf-8")
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    out = HERE / "AIGC周度转化监测看板.html"
    out.write_text(html, encoding="utf-8")
    # GitHub Pages 以 index.html 作为首页
    (HERE / "index.html").write_text(html, encoding="utf-8")
    print(f"{len(data)} 周，最新 {data[-1]['w']} → {out.name}")


if __name__ == "__main__":
    main()
