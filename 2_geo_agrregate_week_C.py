import xarray as xr
import pandas as pd
from pathlib import Path

dossier = Path("Data/raw")

# 1. Ouvrir les 13 fichiers et les coller bout à bout dans le temps
fichiers = sorted(dossier.glob("temp_*.nc"))
cubes = [xr.open_dataset(f) for f in fichiers]

# Le nom de la dimension temps varie selon les versions du CDS
nom_temps = "valid_time" if "valid_time" in cubes[0].dims else "time"
ds = xr.concat(cubes, dim=nom_temps)

print(ds)   # regarde la structure : dimensions, nom de la variable

# 2. Passer en DataFrame : une ligne = un jour x un carré
df = ds["t2m"].to_dataframe().reset_index()
df = df.rename(columns={nom_temps: "date", "latitude": "lat", "longitude": "lon"})
df = df[["date", "lat", "lon", "t2m"]]

# 3. Kelvin -> Celsius
df["temp_c"] = df["t2m"] - 273.15
df = df.drop(columns="t2m")

# 4. Supprimer la mer (ERA5-Land ne donne rien sur l'eau : valeurs vides)
df = df.dropna(subset=["temp_c"])

# 5. Rattacher chaque jour à sa semaine ACLED (qui commence le samedi)
df["date"] = pd.to_datetime(df["date"]).dt.normalize()
decalage = (df["date"].dt.dayofweek - 5) % 7        # samedi = 5
df["week"] = df["date"] - pd.to_timedelta(decalage, unit="D")

# 6. Garder la période ACLED
df = df[(df["week"] >= "2025-03-15") & (df["week"] <= "2026-03-14")]

# 7. Moyenne par semaine et par carré
hebdo = (df.groupby(["week", "lat", "lon"], as_index=False)
           .agg(temp_moy=("temp_c", "mean"),
                temp_max_hebdo=("temp_c", "max"),
                nb_jours=("temp_c", "count")))

print(hebdo.head())
print(hebdo["week"].nunique(), "semaines")       # doit afficher 53
print(hebdo["nb_jours"].value_counts())          # doit être 7 partout

Path("Data/processed").mkdir(parents=True, exist_ok=True)
hebdo.to_csv("Data/processed/temp_hebdo_grille.csv", index=False)