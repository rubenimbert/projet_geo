import pandas as pd

# ---------- 1. Température par gouvernorat x semaine ----------
hebdo = pd.read_csv("Data/processed/temp_hebdo_grille.csv", parse_dates=["week"])
hebdo[["lat", "lon"]] = hebdo[["lat", "lon"]].round(1)

attribution = pd.read_csv("Data/processed/carres_gouvernorats.csv")

# Dictionnaire geoBoundaries -> ACLED
correspondance = {
    "Abyan Governorate": "Abyan",
    "Ad Dali' Governorate": "Ad Dali",
    "‘Adan Governorate": "Aden",
    "Al Bayda' Governorate": "Al Bayda",
    "Al Hudaydah Governorate": "Al Hudaydah",
    "Al Jawf Governorate": "Al Jawf",
    "Al Mahrah Governorate": "Al Mahrah",
    "Al Mahwit Governorate": "Al Mahwit",
    "Sanʿaʾ": "Amanat al Asimah",
    "'Amran Governorate": "Amran",
    "Dhamar Governorate": "Dhamar",
    "Hadhramaut": "Hadramawt",
    "Hajjah Governorate": "Hajjah",
    "Ibb Governorate": "Ibb",
    "Lahij Governorate": "Lahij",
    "Ma'rib Governorate": "Marib",
    "Raymah Governorate": "Raymah",
    "Sa'dah Governorate": "Sadah",
    "Sanʿaʾ Governorate": "Sanaa",
    "Shabwah Governorate": "Shabwah",
    "Socotra": "Suqutra",
    "Ta'izz Governorate": "Taizz",
}
attribution["admin1"] = attribution["admin1"].map(correspondance)
assert attribution["admin1"].notna().all(), "un nom n'a pas été traduit"

fusion = hebdo.merge(attribution, on=["lat", "lon"], how="inner")
fusion["temp_x_poids"] = fusion["temp_moy"] * fusion["poids"]

temp = (fusion.groupby(["admin1", "week"], as_index=False)
              .agg(somme_temp=("temp_x_poids", "sum"),
                   somme_poids=("poids", "sum"),
                   temp_max=("temp_max_hebdo", "max"),
                   nb_carres=("poids", "count")))
temp["temp_moy"] = temp["somme_temp"] / temp["somme_poids"]
temp = temp.drop(columns=["somme_temp", "somme_poids"])

# ---------- 2. ACLED par gouvernorat x semaine ----------
acled = pd.read_csv("Data/raw/yemen_events.csv", encoding="utf-8-sig", parse_dates=["week"])
acled = acled[acled["country"] == "Yemen"]

totaux = acled.groupby(["admin1", "week"], as_index=False)[["events", "fatalities"]].sum()

par_type = acled.pivot_table(index=["admin1", "week"], columns="event_type",
                             values="events", aggfunc="sum", fill_value=0).reset_index()
par_type.columns.name = None

# ---------- 3. Panel complet 22 x 53 ----------
panel = pd.MultiIndex.from_product(
    [sorted(temp["admin1"].unique()), sorted(temp["week"].unique())],
    names=["admin1", "week"]).to_frame(index=False)

base = (panel.merge(temp, on=["admin1", "week"], how="left")
             .merge(totaux, on=["admin1", "week"], how="left")
             .merge(par_type, on=["admin1", "week"], how="left"))

colonnes_conflit = ["events", "fatalities"] + [c for c in par_type.columns if c not in ("admin1", "week")]
base[colonnes_conflit] = base[colonnes_conflit].fillna(0).astype(int)

# ---------- 4. Contrôles ----------
print(base.shape)                                   # (1166, ...)
print(base.isna().sum().sum(), "valeurs manquantes")
print("Événements ACLED :", acled["events"].sum(), "| dans la base :", base["events"].sum())
print(base.head())

base.to_csv("Data/processed/yemen_panel_final.csv", index=False)