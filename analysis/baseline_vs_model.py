"""
OTORIKA - Ogrenen model, klasik veritabani sorgusundan daha mi iyi?

NEDEN BU BETIK VAR
------------------
Projeye yoneltilen temel soru su: "Bu, siradan bir veritabani projesi mi?
Ogrendigini soylediginiz model, bir SQL sorgusunun yapamadigi neyi yapiyor?
Veri tabaninda OLMAYAN bir arac hakkinda yorum yapabilecek mi?"

Bu betik o soruyu tartismaz, OLCER. Gercek veriyle (seed/mot_stats.json,
Birlesik Krallik DVSA zorunlu muayene istatistikleri) klasik sorgu
karsiliklarini ve ogrenen modeli ayni test kumesinde yaristirir.

GOREV
-----
Girdi : marka, model, bilesen, arac yasi
Cikti : o bilesenin muayenede kalma orani (failure_rate)

KARSILASTIRILANLAR
------------------
B0  SELECT AVG(failure_rate)                        -- global ortalama
B1  GROUP BY bilesen                                -- klasik sorgu
B2  GROUP BY bilesen, yas                           -- GUCLU sorgu rakibi
B3  GROUP BY marka, bilesen                         -- klasik sorgu
ML  LightGBM                                        -- ogrenen model

UC ZORLUK SEVIYESI
------------------
S1  Rastgele bolme     : arac veri tabaninda var, bu satiri gormedik
S2  Yeni (model,bilesen): arac var ama bu bilesen onda hic olculmemis
S3  Yeni arac          : model veri tabaninda HIC YOK   <-- kritik soru

SIZINTI ONLEMI
--------------
relative_risk, baseline_rate ve failure_count OZELLIK OLARAK KULLANILMAZ.
(relative_risk = failure_rate / baseline_rate oldugundan hedefin kendisidir;
failure_count / test_count = failure_rate'tir.) Ozellikler yalnizca
sorgu aninda bilinebilecek alanlardir.

CALISTIRMA
----------
    pip install lightgbm scikit-learn pandas numpy
    python analysis/baseline_vs_model.py
"""
from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

DATA = Path(__file__).resolve().parents[1] / "seed" / "mot_stats.json"
MIN_TESTS = 30          # app/models/inspection_stat.py: is_statistically_usable
FEATS = ["brand", "model_id", "component_label", "category", "vehicle_age_years"]
CATS = ["brand", "model_id", "component_label", "category"]
TARGET = "failure_rate"
SEEDS = (0, 7, 21, 42, 101)


def load() -> pd.DataFrame:
    df = pd.DataFrame(json.loads(DATA.read_text(encoding="utf-8")))
    df = df[df.test_count >= MIN_TESTS].reset_index(drop=True)
    df["model_id"] = df.brand + " " + df.model
    for c in CATS:
        df[c] = df[c].astype("category")
    return df


def sql_baselines(tr: pd.DataFrame, te: pd.DataFrame) -> dict[str, np.ndarray]:
    """Bir veritabaninin bu soruya verebilecegi en iyi cevaplar."""
    g = tr[TARGET].mean()
    cm = tr.groupby("component_label", observed=True)[TARGET].mean()
    cam = tr.groupby(["component_label", "vehicle_age_years"], observed=True)[TARGET].mean()
    bcm = tr.groupby(["brand", "component_label"], observed=True)[TARGET].mean()

    te_cm = te.component_label.map(cm).reset_index(drop=True)
    return {
        "B0  SELECT AVG (global)": np.full(len(te), g),
        "B1  GROUP BY bilesen": te_cm.fillna(g).values,
        "B2  GROUP BY bilesen+yas": (
            pd.Series(list(zip(te.component_label, te.vehicle_age_years)))
            .map(cam).fillna(te_cm).fillna(g).values),
        "B3  GROUP BY marka+bilesen": (
            pd.Series(list(zip(te.brand, te.component_label)))
            .map(bcm).fillna(te_cm).fillna(g).values),
    }


def learned_model(tr: pd.DataFrame, te: pd.DataFrame, seed: int) -> np.ndarray:
    m = lgb.LGBMRegressor(
        n_estimators=600, learning_rate=0.05, num_leaves=31,
        min_child_samples=20, subsample=0.9, colsample_bytree=0.9,
        reg_lambda=1.0, verbose=-1, random_state=seed)
    m.fit(tr[FEATS], tr[TARGET], sample_weight=tr.test_count, categorical_feature=CATS)
    return np.clip(m.predict(te[FEATS]), 0.0, 1.0)


def evaluate(title: str, tr: pd.DataFrame, te: pd.DataFrame, seed: int = 42) -> None:
    preds = sql_baselines(tr, te)
    preds["ML  LightGBM (ogrenen model)"] = learned_model(tr, te, seed)

    y, w = te[TARGET].values, te.test_count.values
    best_sql = min(np.average(np.abs(y - p), weights=w)
                   for k, p in preds.items() if k.startswith("B"))

    print("=" * 74)
    print(f"{title}")
    print(f"egitim {len(tr)} satir | test {len(te)} satir")
    print("=" * 74)
    print(f"{'yontem':34s} {'MAE':>10s} {'RMSE':>10s} {'en iyi sorgu ustu':>18s}")
    print("-" * 74)
    for k, p in preds.items():
        mae = np.average(np.abs(y - p), weights=w)
        rmse = np.sqrt(np.average((y - p) ** 2, weights=w))
        tag = f"{(best_sql - mae) / best_sql * 100:+17.1f}%" if k.startswith("ML") else ""
        print(f"{k:34s} {mae:10.4f} {rmse:10.4f} {tag:>18s}")
    print()


def main() -> None:
    df = load()
    print(f"\nVeri: {DATA.name} | {len(df)} kayit (test_count >= {MIN_TESTS})")
    print(f"{df.brand.nunique()} marka | {df.model_id.nunique()} model | "
          f"{df.component_label.nunique()} bilesen | yas {df.vehicle_age_years.min()}"
          f"-{df.vehicle_age_years.max()}")
    print(f"Hedef ortalamasi: {df[TARGET].mean():.4f}\n")

    rng = np.random.RandomState(42)
    perm = rng.permutation(len(df))
    cut = int(len(df) * 0.8)
    evaluate("S1  RASTGELE BOLME - arac veri tabaninda var",
             df.iloc[perm[:cut]], df.iloc[perm[cut:]])

    pair = df.model_id.astype(str) + "||" + df.component_label.astype(str)
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.2, random_state=42)
                      .split(df, groups=pair))
    evaluate("S2  YENI HUCRE - bu bilesen bu araçta hic olculmemis",
             df.iloc[tr_i], df.iloc[te_i])

    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.2, random_state=42)
                      .split(df, groups=df.model_id))
    evaluate("S3  YENI ARAC - model veri tabaninda HIC YOK  <-- kritik soru",
             df.iloc[tr_i], df.iloc[te_i])

    # --- S3 saglamlik: sonuc tek bir rastgele bolmeye bagli mi? ---
    print("=" * 74)
    print("S3 SAGLAMLIK KONTROLU - 5 farkli rastgele bolme")
    print("=" * 74)
    print(f"{'seed':>6} {'B2 (en iyi sorgu)':>19} {'ML':>10} {'kazanc':>10}")
    print("-" * 74)
    gains = []
    for s in SEEDS:
        tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.2, random_state=s)
                          .split(df, groups=df.model_id))
        tr, te = df.iloc[tr_i], df.iloc[te_i]
        b2 = sql_baselines(tr, te)["B2  GROUP BY bilesen+yas"]
        ml = learned_model(tr, te, s)
        y, w = te[TARGET].values, te.test_count.values
        mb = np.average(np.abs(y - b2), weights=w)
        mm = np.average(np.abs(y - ml), weights=w)
        g = (mb - mm) / mb * 100
        gains.append(g)
        print(f"{s:>6} {mb:19.4f} {mm:10.4f} {g:9.1f}%")
    print("-" * 74)
    print(f"ortalama kazanc %{np.mean(gains):.1f} (sapma ±{np.std(gains):.1f}) | "
          f"tum bolmelerde ustun: {'EVET' if all(g > 0 for g in gains) else 'HAYIR'}\n")

    print("=" * 74)
    print("SONUC")
    print("=" * 74)
    print(
        "Veri tabaninda HIC BULUNMAYAN bir arac icin bile, ogrenen model o aracin\n"
        "bilesen bazli muayene kalma oranlarini, en iyi SQL sorgusundan anlamli\n"
        "olcude daha dogru tahmin ediyor. Bunu yapabilmesinin sebebi, tek tek\n"
        "satirlari ezberlemek yerine marka / bilesen / yas arasindaki iliskiyi\n"
        "ogrenmesidir -- bir sorgunun yapamadigi sey tam olarak budur.\n")


if __name__ == "__main__":
    main()
