import requests
import geopandas as gpd
import pandas as pd
from shapely.geometry import box
from pathlib import Path

# ---------- 1. Contours des gouvernorats ----------
chemin = Path("Data/raw/yemen_adm1.geojson")
if not chemin.exists():
    infos = requests.get("https://www.geoboundaries.org/api/current/gbOpen/YEM/ADM1/").json()
    chemin.write_bytes(requests.get(infos["gjDownloadURL"]).content)

gouv = gpd.read_file(chemin)[["shapeName", "geometry"]]
print(gouv.crs)

# Comparaison des noms avec ACLED (pour le dictionnaire plus tard)
acled = pd.read_csv("Data/raw/yemen_events.csv", encoding="utf-8-sig")
noms_acled = set(acled.loc[acled["country"] == "Yemen", "admin1"])
noms_geo = set(gouv["shapeName"])
print("ACLED seulement :", sorted(noms_acled - noms_geo))
print("geoBoundaries seulement :", sorted(noms_geo - noms_acled))

# ---------- 2. Transformer chaque point de grille en carré ----------
hebdo = pd.read_csv("Data/processed/temp_hebdo_grille.csv")
grille = hebdo[["lat", "lon"]].drop_duplicates().round(1)

demi = 0.05   # les coordonnées ERA5-Land sont le CENTRE du carré
carres = gpd.GeoDataFrame(
    grille,
    geometry=[box(lon - demi, lat - demi, lon + demi, lat + demi)
              for lat, lon in zip(grille["lat"], grille["lon"])],
    crs="EPSG:4326",
)

# ---------- 3. Intersection carrés x gouvernorats ----------
morceaux = gpd.overlay(carres, gouv, how="intersection")

# Surface de chaque morceau (projection à surfaces égales)
morceaux["surface"] = morceaux.to_crs("EPSG:6933").area

# Surface totale de chaque carré (pour calculer la part)
carres["surface_carre"] = carres.to_crs("EPSG:6933").area
morceaux = morceaux.merge(carres[["lat", "lon", "surface_carre"]], on=["lat", "lon"])

# Poids = part du carré qui est dans ce gouvernorat (entre 0 et 1)
morceaux["poids"] = morceaux["surface"] / morceaux["surface_carre"]

attribution = morceaux[["lat", "lon", "shapeName", "poids"]].rename(columns={"shapeName": "admin1"})

print(len(grille), "carrés au départ ->", len(attribution), "carrés qui touchent le Yémen")
print(attribution["admin1"].value_counts())

attribution.to_csv("Data/processed/carres_gouvernorats.csv", index=False)

# ---------- 4. Carte de contrôle ----------
garde = carres.merge(attribution, on=["lat", "lon"])
ax = garde.plot(column="admin1", figsize=(10, 6), alpha=0.6)
gouv.boundary.plot(ax=ax, color="black", linewidth=0.5)