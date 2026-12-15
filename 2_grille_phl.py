import xarray as xr
import pandas as pd
import os
from shapely.geometry import box
import geopandas as gpd
import matplotlib.pyplot as plt

path = os.path.join('Data','raw')

ds = xr.open_mfdataset(os.path.join(path, "temp_*_PHL.nc"))

temp = ds['t2m'] - 273.15

#print(temp.to_series().describe)
#print(df)
#print(temp.sel(valid_time = '2016-01-31', latitude = 16.0, longitude = 117.569, method= "nearest"))

terre = temp.notnull().any(dim="valid_time")

cellules = terre.to_dataframe(name="terre").reset_index()
cellules = cellules[cellules["terre"]]

carres = [box(lon - 0.05, lat - 0.05, lon + 0.05, lat + 0.05)
          for lat, lon in zip(cellules["latitude"], cellules["longitude"])]

land = gpd.GeoDataFrame(cellules, geometry=carres, crs="EPSG:4326")
#print(len(land))

# Contour GADM : téléchargé une seule fois, puis lu en local
url = "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PHL_0.json"
chemin_contour = os.path.join(path, "gadm41_PHL_0.gpkg")
if os.path.exists(chemin_contour):
    gdf = gpd.read_file(chemin_contour)
else:
    gdf = gpd.read_file(url)
    gdf.to_file(chemin_contour, driver="GPKG")

land_phl = gpd.sjoin(land, gdf, predicate="intersects")

exclus = land[~land.index.isin(land_phl.index)]
#print(len(exclus))

#print(ds.sizes["valid_time"])          # 731 

terre_all = temp.notnull().all(dim="valid_time")
#print((terre == terre_all).all().values)   # True

# Sauvegarde de la grille AVANT la carte
dossier_processed = os.path.join("Data", "processed")
os.makedirs(dossier_processed, exist_ok=True)

grille = land_phl[["latitude", "longitude", "geometry"]].copy()
grille["cell_id"] = grille["latitude"].round(1).astype(str) + "_" + grille["longitude"].round(1).astype(str)
grille.to_file(os.path.join(dossier_processed, "grille_phl.gpkg"), driver="GPKG")
print(f"Grille enregistrée : {len(grille)} cellules")

'''
# Carte de vérification, enregistrée en image (ne bloque plus le script)
ax = gdf.plot(color="lightgrey", figsize=(8, 10))
land_phl.boundary.plot(ax=ax, linewidth=0.3, color="red")
plt.savefig(os.path.join(dossier_processed, "carte_grille.png"), dpi=200)
'''

