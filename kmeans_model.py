import numpy as np
from collections import defaultdict
import json


class KMeansModel:
    """
    Implémentation de l'algorithme K-Means pour le clustering de crimes.
    Utilise latitude, longitude et encodage du type de crime.
    """

    TYPE_CRIME_MAP = {
        'vol': 0, 'agression': 1, 'trafic': 2, 'meurtre': 3,
        'cambriolage': 4, 'fraude': 5, 'vandalisme': 6, 'autre': 7
    }

    CLUSTER_COLORS = [
        '#e74c3c', '#3498db', '#2ecc71', '#f39c12',
        '#9b59b6', '#1abc9c', '#e67e22', '#34495e',
        '#e91e63', '#00bcd4'
    ]

    CLUSTER_LABELS = [
        'Zone Rouge - Haute criminalité',
        'Zone Bleue - Trafic dominant',
        'Zone Verte - Faible risque',
        'Zone Orange - Vols fréquents',
        'Zone Violette - Agressions',
        'Zone Turquoise - Mixte',
        'Zone Ambre - Surveillance',
        'Zone Grise - Données limitées',
        'Zone Rose - Fraudes',
        'Zone Cyan - En observation',
    ]

    def __init__(self, k=4, max_iter=300, random_state=42):
        self.k = k
        self.max_iter = max_iter
        self.random_state = random_state
        self.centroids = None
        self.labels_ = None
        self.inertia_ = 0.0
        self.n_iter_ = 0
        self.is_fitted = False

    def _encode_features(self, crimes):
        """Encode les crimes en vecteurs numériques normalisés."""
        features = []
        for c in crimes:
            lat = float(c['latitude'])
            lon = float(c['longitude'])
            type_enc = self.TYPE_CRIME_MAP.get(
                str(c.get('type_crime', 'autre')).lower(), 7
            ) / 7.0  # normaliser 0-1
            heure = self._parse_hour(c.get('heure_crime', '12:00'))
            heure_norm = heure / 23.0
            features.append([lat, lon, type_enc * 5, heure_norm * 5])
        return np.array(features, dtype=float)

    def _parse_hour(self, heure_str):
        try:
            return int(str(heure_str).split(':')[0])
        except Exception:
            return 12

    def fit(self, crimes):
        """Entraîne le modèle K-means sur la liste de crimes."""
        if not crimes or len(crimes) < self.k:
            self.k = max(1, len(crimes))

        X = self._encode_features(crimes)
        np.random.seed(self.random_state)

        # Initialisation K-means++ like
        idx = [np.random.randint(0, len(X))]
        for _ in range(self.k - 1):
            dists = np.array([min(np.linalg.norm(x - X[i]) ** 2 for i in idx) for x in X])
            probs = dists / dists.sum()
            idx.append(np.random.choice(len(X), p=probs))

        self.centroids = X[idx].copy()
        labels = np.zeros(len(X), dtype=int)

        for iteration in range(self.max_iter):
            # Assignation
            new_labels = np.array([
                np.argmin([np.linalg.norm(x - c) for c in self.centroids])
                for x in X
            ])

            # Mise à jour des centroïdes
            new_centroids = np.array([
                X[new_labels == j].mean(axis=0) if np.any(new_labels == j) else self.centroids[j]
                for j in range(self.k)
            ])

            self.n_iter_ = iteration + 1

            if np.allclose(new_centroids, self.centroids):
                break

            self.centroids = new_centroids
            labels = new_labels

        self.labels_ = labels.tolist()

        # Inertie (WCSS)
        self.inertia_ = sum(
            np.linalg.norm(X[i] - self.centroids[self.labels_[i]]) ** 2
            for i in range(len(X))
        )
        self.is_fitted = True
        return self

    def predict(self, lat, lon, type_crime='autre', heure='12:00'):
        """Prédit le cluster pour un nouveau point."""
        if not self.is_fitted or self.centroids is None:
            return -1
        type_enc = self.TYPE_CRIME_MAP.get(type_crime.lower(), 7) / 7.0
        heure_norm = self._parse_hour(heure) / 23.0
        x = np.array([lat, lon, type_enc * 5, heure_norm * 5])
        return int(np.argmin([np.linalg.norm(x - c) for c in self.centroids]))

    def get_cluster_info(self, crimes):
        """Retourne les infos par cluster après fit."""
        if not self.is_fitted:
            return []

        clusters = defaultdict(list)
        for i, crime in enumerate(crimes):
            cluster_id = self.labels_[i]
            clusters[cluster_id].append(crime)

        result = []
        for cid in range(self.k):
            members = clusters.get(cid, [])
            centroid = self.centroids[cid]
            result.append({
                'id': cid,
                'label': self.CLUSTER_LABELS[cid % len(self.CLUSTER_LABELS)],
                'color': self.CLUSTER_COLORS[cid % len(self.CLUSTER_COLORS)],
                'count': len(members),
                'centroid_lat': round(float(centroid[0]), 5),
                'centroid_lon': round(float(centroid[1]), 5),
                'crimes': members,
                'types': _count_by_key(members, 'type_crime'),
                'quartiers': _count_by_key(members, 'quartier'),
            })
        return result

    def elbow_scores(self, crimes, k_range=range(2, 8)):
        """Calcule les scores inertie pour la méthode du coude."""
        scores = []
        for k in k_range:
            m = KMeansModel(k=k, random_state=self.random_state)
            m.fit(crimes)
            scores.append({'k': k, 'inertia': round(m.inertia_, 2)})
        return scores

    def to_json(self):
        return json.dumps({
            'k': self.k,
            'centroids': self.centroids.tolist() if self.centroids is not None else [],
            'labels': self.labels_,
            'inertia': self.inertia_,
            'n_iter': self.n_iter_,
            'is_fitted': self.is_fitted,
        })

    @classmethod
    def from_json(cls, data):
        obj = json.loads(data)
        m = cls(k=obj['k'])
        m.centroids = np.array(obj['centroids']) if obj['centroids'] else None
        m.labels_ = obj['labels']
        m.inertia_ = obj['inertia']
        m.n_iter_ = obj['n_iter']
        m.is_fitted = obj['is_fitted']
        return m


def _count_by_key(items, key):
    counts = defaultdict(int)
    for item in items:
        counts[item.get(key, 'inconnu')] += 1
    return dict(counts)