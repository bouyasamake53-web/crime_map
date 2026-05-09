import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from datetime import datetime

# ======================
# 1. DONNÉES DES CRIMES
# ======================
crimes_data = [
    {"id": 1, "latitude": 48.85, "longitude": 2.35, "type_crime": "vol", "heure_crime": "14:00"},
    {"id": 2, "latitude": 48.86, "longitude": 2.36, "type_crime": "agression", "heure_crime": "22:00"},
    {"id": 3, "latitude": 45.75, "longitude": 4.85, "type_crime": "trafic", "heure_crime": "03:00"},
    {"id": 4, "latitude": 48.84, "longitude": 2.34, "type_crime": "vol", "heure_crime": "18:30"},
    {"id": 5, "latitude": 45.76, "longitude": 4.86, "type_crime": "agression", "heure_crime": "21:15"},
    {"id": 6, "latitude": 48.87, "longitude": 2.37, "type_crime": "trafic", "heure_crime": "02:00"},
    {"id": 7, "latitude": 45.74, "longitude": 4.84, "type_crime": "vol", "heure_crime": "12:45"},
    {"id": 8, "latitude": 48.83, "longitude": 2.33, "type_crime": "agression", "heure_crime": "23:30"}
]

# ======================
# 2. PRÉPARATION DES DONNÉES POUR KMEANS
# ======================
# Extraire uniquement les coordonnées géographiques (features numériques)
coordinates = np.array([[c["latitude"], c["longitude"]] for c in crimes_data])

print("📊 Données chargées :")
print(f"   {len(crimes_data)} crimes enregistrés")
print(f"   Coordonnées :\n{coordinates}\n")

# ======================
# 3. APPLICATION DE KMEANS
# ======================
k = 2  # 2 clusters (ex: Paris vs Lyon)
kmeans = KMeans(n_clusters=k, max_iter=1000, n_init=10, random_state=42)
kmeans.fit(coordinates)

# Récupérer les labels (cluster de chaque crime)
labels = kmeans.labels_

# ======================
# 4. AFFICHAGE DES RÉSULTATS
# ======================
print("🔍 RÉSULTATS DU CLUSTERING :")
print("=" * 50)

for i, crime in enumerate(crimes_data):
    cluster = labels[i]
    # Heure en format lisible
    heure = crime["heure_crime"]
    
    print(f"Crime #{crime['id']} : {crime['type_crime']:10} | "
          f"Position: ({crime['latitude']}, {crime['longitude']}) | "
          f"Heure: {heure:5} | 🏷️  Cluster: {cluster}")

print("\n" + "=" * 50)
print(f"📌 Centres des clusters (coordonnées) :")
for i, center in enumerate(kmeans.cluster_centers_):
    print(f"   Cluster {i} : latitude {center[0]:.4f}, longitude {center[1]:.4f}")

# ======================
# 5. STATISTIQUES SUPPLÉMENTAIRES
# ======================
print("\n📈 STATISTIQUES PAR CLUSTER :")
for cluster_id in range(k):
    crimes_in_cluster = [crimes_data[i] for i in range(len(labels)) if labels[i] == cluster_id]
    print(f"\nCluster {cluster_id} ({len(crimes_in_cluster)} crimes) :")
    
    # Types de crimes dans ce cluster
    types = [c["type_crime"] for c in crimes_in_cluster]
    from collections import Counter
    for crime_type, count in Counter(types).items():
        print(f"   - {crime_type}: {count}")
    
    # Période majoritaire
    heures = [int(c["heure_crime"].split(":")[0]) for c in crimes_in_cluster]
    if heures:
        heure_moy = sum(heures) / len(heures)
        if heure_moy < 12:
            periode = "matin"
        elif heure_moy < 18:
            periode = "après-midi"
        else:
            periode = "nuit/soirée"
        print(f"   - Période dominante : {periode}")

# ======================
# 6. FONCTION POUR PRÉDIRE LE CLUSTER D'UN NOUVEAU CRIME
# ======================
def predire_cluster(latitude, longitude):
    """Prédit dans quel cluster se situerait un nouveau crime"""
    nouveau_crime = np.array([[latitude, longitude]])
    cluster = kmeans.predict(nouveau_crime)[0]
    return cluster

print("\n🔮 TEST DE PRÉDICTION :")
test_cluster = predire_cluster(48.855, 2.355)
print(f"   Un nouveau crime à (48.855, 2.355) serait dans le cluster {test_cluster}")

test_cluster2 = predire_cluster(45.755, 4.855)
print(f"   Un nouveau crime à (45.755, 4.855) serait dans le cluster {test_cluster2}")