import cdsapi
import calendar
from pathlib import Path
import geopandas as gpd

url = "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PHL_0.json"
gdf = gpd.read_file(url)

ouest, sud, est, nord = gdf.total_bounds
nord += 0.5
sud -= 0.5
ouest -= 0.5
est += 0.5

coor_nose = [float(nord.round(1)), float(ouest.round(1)), float(sud.round(1)), float(est.round(1))]


dataset = "derived-era5-land-daily-statistics"
dossier = Path("Data/raw")
dossier.mkdir(parents=True, exist_ok=True)

# Les 13 mois couverts par ACLED : mars 2025 -> mars 2026
mois_a_telecharger = [(2016, m) for m in range(1, 13)] + [(2017, m) for m in range(1, 13)]
#mois = [(2024,m) for m in range (9,12)] + [(2025,m) for m in range (1,8)]

client = cdsapi.Client()

for annee, mois in mois_a_telecharger:
    fichier = dossier / f"temp_{annee}_{mois:02d}_PHL.nc"

    # Si le fichier existe déjà, on ne le retélécharge pas
    if fichier.exists():
        print(f"{fichier.name} déjà présent")
        continue

    nb_jours = calendar.monthrange(annee, mois)[1]   # 28, 29, 30 ou 31

    request = {
        "variable": ["2m_temperature"],
        "year": [str(annee)],
        "month": [f"{mois:02d}"],
        "day": [f"{j:02d}" for j in range(1, nb_jours + 1)],
        "daily_statistic": "daily_mean",
        "time_zone": "utc+08:00",
        "frequency": "1_hourly",
        "area": [coor_nose[0], coor_nose[1], coor_nose[2], coor_nose[3]],
    }

    print(f"Téléchargement {annee}-{mois:02d}...")
    client.retrieve(dataset, request, str(fichier))

print('done')