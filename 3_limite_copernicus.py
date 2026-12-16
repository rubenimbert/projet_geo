import os
import pandas as pd
import geopandas as gpd
import pyproj


path_raw = os.path.join('Data', 'raw')
path_processed = os.path.join('Data', 'processed')
chemin_lourd = os.path.join(path_raw, 'Asia-Pacific_2016-2024_Aug30.csv')
chemin_filtre = os.path.join(path_processed, 'Philippines_2016-2017.csv')

if os.path.exists(chemin_filtre):
    # Le petit fichier existe déjà : on le charge directement
    df = pd.read_csv(chemin_filtre, parse_dates=["event_date"], dayfirst=True)
else:
    # Sinon, on lit le gros fichier, on filtre et on sauvegarde
    df = pd.read_csv(chemin_lourd, parse_dates=["event_date"], dayfirst=True)
    df = df[(df['iso'] == 608) & (df['year'].isin([2016, 2017]))].copy()
    df.to_csv(chemin_filtre, index=False)

#print(len(df))
#print(df.value_counts(df['year']))

colonnes = ["event_id_cnty", "event_date", "event_type", "sub_event_type",
            "fatalities", "latitude", "longitude", "geo_precision", "admin1", "admin2"]
df = df[colonnes]

events = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["longitude"], df["latitude"]), crs="EPSG:4326")

#print(events.head())

#on va chercher la grille qu'on avait enregistré sur le 2_ : id , lat, long, 4 coins du carré.
grille = gpd.read_file(os.path.join(path_processed,'grille_phl.gpkg'))

#on passe les lat longitude en mètres (UTM 51 N)
event_m = events.to_crs(32651)
carres_m = grille.to_crs(32651)
#print(grille.describe())
rattache = gpd.sjoin_nearest(event_m, carres_m, distance_col="distance_m")

'''
print(len(events),
      len(rattache),
      rattache["distance_m"].describe())
# 1. Les événements hors cellule terrestre
hors = rattache[rattache["distance_m"] > 0]
print(len(hors))
# 2. La répartition de leurs distances
print(hors["distance_m"].describe())
# 3. Les 10 plus lointains
print(hors.sort_values("distance_m", ascending=False)[["distance_m", "admin1", "admin2", "event_type"]].head(10))
print(hors["distance_m"].quantile([0.90, 0.95, 0.99]))
print(hors[hors["distance_m"] > 10000]["admin2"].value_counts())
'''

seuil = 11000
garde = rattache[rattache["distance_m"] <= seuil]
perdus = rattache[rattache["distance_m"] > seuil]
'''
print(len(garde), len(perdus))
print(perdus["admin2"].value_counts())

print(list(rattache))
'''

garde = garde[['event_id_cnty', 'event_date', 'event_type', 'sub_event_type',
                     'fatalities', 'latitude_left', 'longitude_left', 'geo_precision',
                       'admin1', 'admin2', 'geometry',
                         'cell_id', 'distance_m']]

garde = garde.rename(columns={"latitude_left": "latitude", "longitude_left": "longitude"})

garde.to_file(os.path.join(path_processed, "events_cellules.gpkg"), driver="GPKG")