from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, send_file)
import json
import os
import csv
import io
from functools import wraps

from database import (init_db, add_crime, get_all_crimes, get_crime_by_id,
                      update_crime_cluster, get_crimes_for_clustering,
                      verify_admin, get_world_crimes, get_world_crime_by_pays,
                      get_stats)
from kmeans_model import KMeansModel
from world_crime_data_old import (WORLD_CRIME_REFERENCE, get_risk_level_color,
                                  get_reference_by_pays, CONTINENTS_STATS)

app = Flask(__name__)
app.secret_key = 'criminalite_kmeans_secret_2024'

# État global du modèle (en mémoire)
_model_state = {'model': None, 'clusters': [], 'last_k': 4}


# ─── Auth ─────────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


# ─── Public routes ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    stats = get_stats()
    crimes = get_all_crimes()
    world = get_world_crimes()[:5]
    return render_template('index.html', stats=stats, recent_crimes=crimes[:5], top_world=world)


@app.route('/public_map')
def public_map():
    crimes = get_all_crimes()
    clusters = _model_state['clusters']
    world_crimes = get_world_crimes()
    return render_template('public_map.html',
                           crimes=json.dumps(crimes),
                           clusters=json.dumps(clusters),
                           world_crimes=json.dumps(world_crimes))


@app.route('/world_crime')
def world_crime():
    db_data = get_world_crimes()
    ref_data = WORLD_CRIME_REFERENCE
    continent_filter = request.args.get('continent', '')

    if continent_filter:
        db_data = [d for d in db_data if d.get('continent') == continent_filter]

    continents = sorted(set(d['continent'] for d in get_world_crimes()))
    return render_template('world_crime.html',
                           world_data=db_data,
                           continents=continents,
                           selected_continent=continent_filter,
                           continents_stats=CONTINENTS_STATS,
                           get_color=get_risk_level_color)


@app.route('/world_crime/<pays>')
def world_crime_detail(pays):
    db_entry = get_world_crime_by_pays(pays)
    ref_entry = get_reference_by_pays(pays)
    if not db_entry and not ref_entry:
        flash('Pays non trouvé.', 'error')
        return redirect(url_for('world_crime'))
    entry = db_entry or ref_entry
    color = get_risk_level_color(entry.get('indice_criminalite', 0))
    return render_template('world_crime_detail.html', pays=entry, color=color)


# ─── Admin routes ─────────────────────────────────────────────────────────────

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if verify_admin(username, password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('Connexion réussie !', 'success')
            return redirect(url_for('admin_dashboard'))
        flash('Identifiants incorrects.', 'error')
    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('Déconnexion réussie.', 'info')
    return redirect(url_for('index'))


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    stats = get_stats()
    crimes = get_all_crimes()
    clusters = _model_state['clusters']
    return render_template('admin_dashboard.html',
                           stats=stats,
                           crimes=crimes[:10],
                           clusters=clusters,
                           model_fitted=_model_state['model'] is not None,
                           last_k=_model_state['last_k'])


@app.route('/admin/add_crime', methods=['GET', 'POST'])
@login_required
def add_crime_route():
    if request.method == 'POST':
        try:
            crime_id = add_crime(
                type_crime=request.form['type_crime'],
                quartier=request.form['quartier'],
                ville=request.form['ville'],
                pays=request.form['pays'],
                latitude=float(request.form['latitude']),
                longitude=float(request.form['longitude']),
                date_crime=request.form['date_crime'],
                heure_crime=request.form['heure_crime'],
                gang=request.form.get('gang', ''),
                description=request.form.get('description', ''),
            )
            flash(f'Crime #{crime_id} enregistré avec succès.', 'success')
            return redirect(url_for('view_data'))
        except Exception as e:
            flash(f'Erreur : {str(e)}', 'error')
    return render_template('add_crime.html')


# ─── NOUVELLE ROUTE : IMPORT CSV ──────────────────────────────────────────────

@app.route('/admin/import_csv', methods=['POST'])
@login_required
def import_csv():
    if 'csv_file' not in request.files:
        flash('Aucun fichier sélectionné', 'error')
        return redirect(url_for('add_crime_route'))
    
    file = request.files['csv_file']
    
    if file.filename == '':
        flash('Nom de fichier vide', 'error')
        return redirect(url_for('add_crime_route'))
    
    if not file.filename.endswith('.csv'):
        flash('Le fichier doit être au format CSV', 'error')
        return redirect(url_for('add_crime_route'))
    
    try:
        content = file.read().decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(content))
        
        crimes_importes = 0
        erreurs = []
        
        for row_num, row in enumerate(csv_reader, start=2):
            try:
                # Support des noms de colonnes flexibles
                latitude = float(row.get('latitude', row.get('lat', 0)))
                longitude = float(row.get('longitude', row.get('lon', 0)))
                type_crime = row.get('type_crime', row.get('type', 'autre'))
                date_crime = row.get('date_crime', row.get('date', '2026-01-01'))
                heure_crime = row.get('heure_crime', row.get('heure', '12:00'))
                quartier = row.get('quartier', 'Inconnu')
                ville = row.get('ville', 'Inconnue')
                pays = row.get('pays', 'France')
                gang = row.get('gang', '')
                description = row.get('description', 'Importé via CSV')
                
                # Validation
                if not (-90 <= latitude <= 90):
                    raise ValueError(f"Latitude invalide: {latitude}")
                if not (-180 <= longitude <= 180):
                    raise ValueError(f"Longitude invalide: {longitude}")
                
                # Insertion dans la base
                add_crime(
                    type_crime=type_crime,
                    quartier=quartier,
                    ville=ville,
                    pays=pays,
                    latitude=latitude,
                    longitude=longitude,
                    date_crime=date_crime,
                    heure_crime=heure_crime,
                    gang=gang,
                    description=description
                )
                crimes_importes += 1
                
            except Exception as e:
                erreurs.append(f"Ligne {row_num}: {str(e)}")
        
        if crimes_importes > 0:
            flash(f'✅ {crimes_importes} crimes importés avec succès!', 'success')
        if erreurs:
            flash(f'⚠️ {len(erreurs)} erreur(s): {" | ".join(erreurs[:3])}', 'warning')
            
    except Exception as e:
        flash(f'Erreur de lecture du CSV: {str(e)}', 'error')
    
    return redirect(url_for('view_data'))


# ─── NOUVELLE ROUTE : TÉLÉCHARGER TEMPLATE CSV ────────────────────────────────

@app.route('/admin/download_template')
@login_required
def download_template():
    # Création du template CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # En-têtes
    writer.writerow(['latitude', 'longitude', 'type_crime', 'date_crime', 'heure_crime', 'quartier', 'ville', 'pays', 'gang', 'description'])
    
    # Lignes d'exemple
    writer.writerow(['48.8566', '2.3522', 'vol', '2026-05-09', '14:30', 'Centre', 'Paris', 'France', '', 'Vol à main armée'])
    writer.writerow(['45.7640', '4.8357', 'agression', '2026-05-08', '22:15', 'Presqu\'île', 'Lyon', 'France', 'Gang des Lyonnais', 'Agression nocturne'])
    writer.writerow(['43.2965', '5.3698', 'trafic', '2026-05-07', '03:00', 'Le Panier', 'Marseille', 'France', '', 'Trafic de stupéfiants'])
    writer.writerow(['48.8738', '2.2950', 'cambriolage', '2026-05-06', '18:45', 'Ternes', 'Paris', 'France', '', 'Cambriolage d\'appartement'])
    
    output.seek(0)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name='template_crimes.csv'
    )


@app.route('/admin/view_data')
@login_required
def view_data():
    crimes = get_all_crimes()
    stats = get_stats()
    return render_template('view_data.html', crimes=crimes, stats=stats)


@app.route('/admin/analyze', methods=['GET', 'POST'])
@login_required
def analyze():
    crimes = get_crimes_for_clustering()
    elbow_data = []
    clusters = []
    model_fitted = False

    if request.method == 'POST':
        k = int(request.form.get('k', 4))
        k = max(2, min(k, min(10, len(crimes))))

        model = KMeansModel(k=k)
        model.fit(crimes)

        # Sauvegarder le clustering dans la DB
        for i, crime in enumerate(crimes):
            update_crime_cluster(crime['id'], model.labels_[i])

        clusters = model.get_cluster_info(crimes)
        elbow_data = model.elbow_scores(crimes)

        _model_state['model'] = model
        _model_state['clusters'] = clusters
        _model_state['last_k'] = k
        model_fitted = True

        flash(f'Analyse K-means terminée avec k={k} clusters ({model.n_iter_} itérations).', 'success')

    elif _model_state['model']:
        clusters = _model_state['clusters']
        model_fitted = True

    return render_template('analyze.html',
                           crimes_count=len(crimes),
                           clusters=clusters,
                           elbow_data=json.dumps(elbow_data),
                           model_fitted=model_fitted,
                           last_k=_model_state['last_k'],
                           crimes_json=json.dumps([dict(c) for c in get_all_crimes()]))


@app.route('/admin/predict_quartier', methods=['GET', 'POST'])
@login_required
def predict_quartier():
    prediction = None
    cluster_info = None

    if request.method == 'POST':
        if not _model_state['model']:
            flash('Veuillez d\'abord lancer une analyse K-means.', 'error')
            return redirect(url_for('analyze'))

        try:
            lat = float(request.form['latitude'])
            lon = float(request.form['longitude'])
            type_crime = request.form.get('type_crime', 'autre')
            heure = request.form.get('heure', '12:00')

            cluster_id = _model_state['model'].predict(lat, lon, type_crime, heure)
            prediction = cluster_id

            clusters = _model_state['clusters']
            if clusters and 0 <= cluster_id < len(clusters):
                cluster_info = clusters[cluster_id]

        except Exception as e:
            flash(f'Erreur de prédiction : {str(e)}', 'error')

    return render_template('predict_quartier.html',
                           prediction=prediction,
                           cluster_info=cluster_info,
                           model_fitted=_model_state['model'] is not None)


@app.route('/admin/results')
@login_required
def results():
    crimes = get_all_crimes()
    clusters = _model_state['clusters']
    stats = get_stats()
    return render_template('results.html',
                           crimes=json.dumps(crimes),
                           clusters=json.dumps(clusters),
                           stats=stats,
                           model_fitted=_model_state['model'] is not None,
                           raw_clusters=clusters)


# ─── API JSON ─────────────────────────────────────────────────────────────────

@app.route('/api/crimes')
def api_crimes():
    crimes = get_all_crimes()
    return jsonify(crimes)


@app.route('/api/clusters')
def api_clusters():
    return jsonify(_model_state['clusters'])


@app.route('/api/world_crimes')
def api_world_crimes():
    data = get_world_crimes()
    for d in data:
        d['color'] = get_risk_level_color(d.get('indice_criminalite', 0))
    return jsonify(data)


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)