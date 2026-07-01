"""
Muzik Oneri API'si — BIRLESIK MODEL
====================================
Iki yaklasimin en iyi yanlari:
  Bizden:   Mahalanobis secenegi, log-tempo, era (year), circumplex agirliklari,
            tur gruplamasi, kaynakli karar mantigi.
  Gemini'den: MinMax olcekleme secenegi, speechiness>0.66 podcast filtresi,
            tum sutunlar icin acik agirlik tablosu (0 = devre disi, seffaf).

Ayar dugmeleri (en uste topladim):
  SCALER  = "standard" | "minmax"
  METRIC  = "weighted" | "mahalanobis"
  USE_YEAR, MIN_POPULARITY, SPEECH_MAX

Calistir:  uvicorn main:app --reload --host 0.0.0.0 --port 8000
NOT: build_model'i etkileyen bir ayari degistirince model.joblib'i SIL.
"""

import os
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.cluster import MiniBatchKMeans
from sklearn.neighbors import NearestNeighbors
from rapidfuzz import process, fuzz

# ===================== AYARLAR =====================
CSV_PATH = "dataset.csv"
CACHE_PATH = "model.joblib"
SCALER = "minmax"        # "standard" veya "minmax"
METRIC = "weighted"      # "weighted" veya "mahalanobis"
USE_YEAR = True          # uretim donemini (era) benzerlige kat
MIN_POPULARITY = 30      # bu populerligin altini ele
SPEECH_MAX = 0.66        # bu degerin ustu = muhtemelen podcast/konusma -> ele
N_CLUSTERS = 50          # sadece tur sutunu yoksa kullanilir

# Tum sutunlar icin agirlik tablosu (0 = modele hic girmez).
# Mahalanobis modunda key/mode/year disindaki sayisal cekirdek kullanilir;
# weighted modunda bu agirliklar dogrudan uygulanir.
FEATURE_WEIGHTS = {
    "valence": 3.0,          # circumplex: nese ekseni (en guvenilir mood gostergesi)
    "energy": 3.0,           # circumplex: arousal ekseni (en guclu mood gostergesi)
    "danceability": 2.0,     # groove / ritim hissi
    "acousticness": 1.5,     # organik vs elektronik doku
    "instrumentalness": 1.5, # vokal vs enstrumantal ayrimi
    "speechiness": 0.7,      # rap/siir ayrimi
    "tempo": 0.7,            # log olceklenir; ham BPM zayif gosterge
    "loudness": 0.5,         # energy ile R=0.7 korelasyon -> dusuk (cift sayimi onle)
    "liveness": 0.5,         # cogunlukla kayit ortami artefakti
    "mode": 0.3,             # major/minor; valence ile ortusur ama biraz ek bilgi
    "key": 0.0,              # tonalite K-NN'de cogunlukla gurultu -> kapali
    "time_signature": 0.0,   # olcu birimi vibe'i degistirmez -> kapali
    "duration_ms": 0.0,      # sure vibe ile alakasiz -> kapali
    "year": 1.0,             # era benzerligi (USE_YEAR ile)
}
# ==================================================


def pick(df, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def build_model():
    df = pd.read_csv(CSV_PATH)

    name_col = pick(df, ["track_name", "name", "track", "title"])
    artist_col = pick(df, ["artist_name", "artists", "artist"])
    year_col = pick(df, ["year"])
    genre_col = pick(df, ["genre", "track_genre"])
    pop_col = pick(df, ["popularity"])

    if name_col is None or artist_col is None:
        raise RuntimeError(
            f"Sarki/sanatci sutunu bulunamadi. Dataset sutunlari: {list(df.columns)}"
        )

    # Agirligi > 0 olan ve dataset'te bulunan sayisal ozellikler (year haric; o ayri)
    feats = [f for f, w in FEATURE_WEIGHTS.items()
             if w > 0 and f != "year" and f in df.columns]
    if len(feats) < 3:
        raise RuntimeError(f"Yeterli ses ozelligi yok. Bulunanlar: {feats}")

    print(f"Algilanan -> sarki:{name_col}, sanatci:{artist_col}, "
          f"pop:{pop_col}, tur:{genre_col}, yil:{year_col}")
    print(f"Aktif ozellikler: {feats}")

    df["x_name"] = df[name_col].astype(str)
    df["x_artist"] = df[artist_col].astype(str).str.replace(r"[\[\]']", "", regex=True)
    df["x_year"] = df[year_col] if year_col else ""
    df["x_genre"] = df[genre_col].astype(str) if genre_col else ""

    # --- Temizlik ---
    df = df.dropna(subset=feats + ["x_name", "x_artist"])
    if pop_col:
        df = df[df[pop_col] >= MIN_POPULARITY]
    # Gemini'nin podcast/konusma filtresi
    if "speechiness" in df.columns:
        before = len(df)
        df = df[df["speechiness"] < SPEECH_MAX]
        print(f"Podcast/konusma filtresi: {before - len(df)} kayit elendi (speechiness>={SPEECH_MAX})")
    df = df.drop_duplicates(subset=["x_name", "x_artist"]).reset_index(drop=True)

    # --- Ozellik muhendisligi ---
    M = df[feats].astype(float).copy()
    matrix_cols = list(feats)

    if "tempo" in M.columns:
        M["tempo"] = np.log2(M["tempo"].clip(lower=1.0))  # logaritmik tempo algisi

    if USE_YEAR and year_col:
        yr = pd.to_numeric(df[year_col], errors="coerce")
        M["year"] = yr.fillna(yr.median()).values
        matrix_cols.append("year")

    # --- Olcekleme: standard veya minmax ---
    scaler = MinMaxScaler() if SCALER == "minmax" else StandardScaler()
    Xs = scaler.fit_transform(M[matrix_cols])
    print(f"Olcekleme: {SCALER}")

    # --- Metrik donusumu ---
    if METRIC == "mahalanobis":
        pca = PCA(whiten=True, random_state=42)  # whitening = Mahalanobis
        X = pca.fit_transform(Xs)
        print("Metrik: MAHALANOBIS (korelasyonlar otomatik temizlendi)")
    else:
        w = np.array([np.sqrt(FEATURE_WEIGHTS.get(c, 1.0)) for c in matrix_cols])
        X = Xs * w
        print("Metrik: AGIRLIKLI EUCLIDEAN")
        print("Agirliklar:", {c: FEATURE_WEIGHTS.get(c, 1.0) for c in matrix_cols})

    X = X.astype(np.float32)

    # --- Gruplama ---
    if genre_col:
        df["group"] = df["x_genre"]
        print("Gruplama: TUR'e gore")
    else:
        km = MiniBatchKMeans(n_clusters=N_CLUSTERS, random_state=42, n_init="auto")
        df["group"] = km.fit_predict(X).astype(str)
        print("Gruplama: K-Means")

    group_models = {}
    for g, sub in df.groupby("group"):
        idx = sub.index.to_numpy()
        nn = NearestNeighbors(n_neighbors=min(21, len(idx)), metric="euclidean", n_jobs=-1)
        nn.fit(X[idx])
        group_models[g] = (nn, idx)

    df["search_key"] = (df["x_name"] + " - " + df["x_artist"]).str.lower()
    df["x_name_lower"] = df["x_name"].str.lower()
    df["x_artist_lower"] = df["x_artist"].str.lower()

    print(f"Toplam grup: {len(group_models)}, ozellik boyutu: {X.shape[1]}")
    return df, X, group_models


if os.path.exists(CACHE_PATH):
    print("Kaydedilmis model bulundu, yukleniyor...")
    DF, X, GROUP_MODELS = joblib.load(CACHE_PATH)
else:
    print("Model kuruluyor... (ilk seferde birkac dakika surebilir)")
    DF, X, GROUP_MODELS = build_model()
    joblib.dump((DF, X, GROUP_MODELS), CACHE_PATH)
    print("Model kaydedildi:", CACHE_PATH)
print(f"Hazir. Toplam {len(DF)} sarki.")


app = FastAPI(title="Muzik Oneri API (birlesik)")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


def _row_out(idx):
    r = DF.iloc[idx]
    year = r["x_year"]
    try:
        year = "" if pd.isna(year) else str(int(year))
    except (ValueError, TypeError):
        year = str(year)
    return {"name": str(r["x_name"]), "artists": str(r["x_artist"]),
            "year": year, "genre": str(r["x_genre"])}


def _find_index(song: str, artist: str):
    song = song.lower().strip()
    artist = artist.lower().strip()
    name_hits = process.extract(
        song, DF["x_name_lower"].tolist(), scorer=fuzz.WRatio, limit=20,
    )
    candidates = [(idx, score) for _, score, idx in name_hits if score >= 80]
    if not candidates:
        return None
    if not artist:
        return candidates[0][0]
    best_idx, best_total = None, -1
    for idx, name_score in candidates:
        a_score = fuzz.WRatio(artist, DF.iloc[idx]["x_artist_lower"])
        total = name_score + a_score
        if total > best_total:
            best_total, best_idx = total, idx
    return best_idx


@app.get("/")
def health():
    return {"status": "ok", "songs": len(DF), "groups": len(GROUP_MODELS),
            "scaler": SCALER, "metric": METRIC}


@app.get("/search")
def search(q: str = Query(..., min_length=2), limit: int = 8):
    results = process.extract(
        q.lower(), DF["search_key"].tolist(), scorer=fuzz.WRatio, limit=limit
    )
    return [{"track_name": DF.iloc[r[2]]["x_name"], "artist": DF.iloc[r[2]]["x_artist"]}
            for r in results]


@app.get("/recommend")
def recommend(song: str = Query(...), artist: str = Query(""), n: int = 20):
    idx = _find_index(song, artist)
    if idx is None:
        raise HTTPException(status_code=404, detail="Sarki veri setinde bulunamadi.")

    g = DF.iloc[idx]["group"]
    nn, member_idx = GROUP_MODELS[g]
    k = min(n + 1, len(member_idx))
    distances, indices = nn.kneighbors([X[idx]], n_neighbors=k)

    pairs = []
    for j, i in enumerate(indices[0]):
        gi = int(member_idx[i])
        if gi != idx:
            pairs.append((gi, float(distances[0][j])))
    pairs = pairs[:n]

    # Mesafeyi yuzdelik uyuma cevir: en yakin ~%99, en uzak ~%60
    recs = []
    if pairs:
        ds = [d for _, d in pairs]
        dmin, dmax = min(ds), max(ds)
        span = (dmax - dmin) or 1.0
        for gi, d in pairs:
            row = _row_out(gi)
            row["match"] = int(round(99 - 39 * (d - dmin) / span))
            recs.append(row)

    return {"base": _row_out(idx), "recommendations": recs}