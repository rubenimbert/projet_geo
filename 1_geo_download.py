import cdsapi
import calendar
from pathlib import Path

dataset = "derived-era5-land-daily-statistics"
dossier = Path("Data/raw")
dossier.mkdir(parents=True, exist_ok=True)

# Les 13 mois couverts par ACLED : mars 2025 -> mars 2026
mois_a_telecharger = [(2025, m) for m in range(3, 13)] + [(2026, m) for m in range(1, 4)]
#mois = [(2024,m) for m in range (9,12)] + [(2025,m) for m in range (1,8)]

client = cdsapi.Client()

for annee, mois in mois_a_telecharger:
    fichier = dossier / f"temp_{annee}_{mois:02d}.nc"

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
        "time_zone": "utc+03:00",
        "frequency": "1_hourly",
        "area": [19, 41.5, 12, 54.8],
    }

    print(f"Téléchargement {annee}-{mois:02d}...")
    client.retrieve(dataset, request, str(fichier))

print("yeahh maan")