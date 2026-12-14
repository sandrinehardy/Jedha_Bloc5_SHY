import pandas as pd

URL_DATA = "https://full-stack-assets.s3.eu-west-3.amazonaws.com/Deployment/get_around_delay_analysis.xlsx"


def load_data():
    return pd.read_excel(URL_DATA)

# on n'utilise que les locations dont le retard de la précédente est connu


def prepare_rentals(df):
    rentals_with_previous = df[df['previous_ended_rental_id'].notna()].copy()
    rentals_with_previous['previous_ended_rental_id'] = rentals_with_previous['previous_ended_rental_id'].astype(int)

    rentals = rentals_with_previous.merge(
        df, how='left',
        left_on='previous_ended_rental_id', right_on='rental_id',
        suffixes=('', '_previous'))
    rentals = rentals.drop(columns=[
        'delay_at_checkout_in_minutes',
        'previous_ended_rental_id_previous',
        'time_delta_with_previous_rental_in_minutes_previous',
        'rental_id_previous',
        'car_id_previous',
    ])

    rentals_with_known_delay = rentals[rentals['delay_at_checkout_in_minutes_previous'].notna()]
    return rentals_with_known_delay

# définition des retards problèmes et locations non impactées par le seuil


def est_en_retard(df):
    return df['delay_at_checkout_in_minutes_previous'] > 0


def est_problematique(df):
    return df['delay_at_checkout_in_minutes_previous'] > df['time_delta_with_previous_rental_in_minutes']


def apres_seuil(df, threshold):
    return df[df['time_delta_with_previous_rental_in_minutes'] >= threshold]

# indicateurs pour un délai donné : locations bloquées, retards et retards problématiques


def indicateurs(rentals_with_known_delay, threshold):
    rentals_with_threshold = apres_seuil(rentals_with_known_delay, threshold)

    en_retard = est_en_retard(rentals_with_threshold)
    probleme = est_problematique(rentals_with_threshold)

    locations_bloquees = len(rentals_with_known_delay) - len(rentals_with_threshold)

    return {
        "locations bloquees": locations_bloquees,
        "% locations bloquees": locations_bloquees / len(rentals_with_known_delay) * 100,
        "nb retards": int(en_retard.sum()),
        "% retards": en_retard.mean() * 100,
        "nb problematiques": int(probleme.sum()),
        "% problematiques": probleme.mean() * 100,
        "% problematiques sur retards": probleme.sum() / en_retard.sum() * 100,
    }

# pour le graphique, ajoute le statut de chaque location (problématique ou non, bloquée ou non)


def statut_locations(rentals_with_known_delay, threshold):
    graph = rentals_with_known_delay.copy()
    graph['bloquee'] = graph['time_delta_with_previous_rental_in_minutes'] < threshold
    graph['problematique'] = est_problematique(graph)

    graph['statut'] = (
        graph['problematique'].map({True: 'Problématique', False: 'Sans problème'})
        + ' '
        + graph['bloquee'].map({True: 'bloquée', False: 'non bloquée'}))
    return graph

# indicateurs pour chaque seuil pour l'affichage du tableau


def tableau_seuils(rentals_with_known_delay):
    lignes = []

    for threshold in range(0, 721, 30):
        rentals_with_threshold = apres_seuil(rentals_with_known_delay, threshold)

        en_retard = est_en_retard(rentals_with_threshold)
        probleme = est_problematique(rentals_with_threshold)
        annulation = rentals_with_threshold['state'] == 'canceled'

        lignes.append({
            'threshold': threshold,
            'locations restantes': len(rentals_with_threshold),
            'locations bloquees': len(rentals_with_known_delay) - len(rentals_with_threshold),
            'retards': en_retard.sum(),
            'problematiques': probleme.sum(),
            'annulees': annulation.sum(),
        })

    tableau = pd.DataFrame(lignes)
    tableau['problematiques empechees'] = tableau['problematiques'].iloc[0] - tableau['problematiques']
    tableau['loc annulees %'] = (tableau['annulees'] / tableau['locations restantes'] * 100).round(1)
    return tableau

# locations perdues et problèmes évités à chaque délai supp. de 30min


def gain_par_tranche(tableau):
    gain = pd.DataFrame({
        'de': (tableau['threshold'] - 30).clip(lower=0),
        'a': tableau['threshold'],
        'locations bloquees en plus': tableau['locations bloquees'].diff(),
        'problemes evites en plus': tableau['problematiques empechees'].diff(),
        'taux annulation %': tableau['loc annulees %'],
    })
    gain = gain.fillna(0)
    col_entieres = ['de', 'a', 'locations bloquees en plus', 'problemes evites en plus']
    gain[col_entieres] = gain[col_entieres].astype(int)
    return gain

# impact du mode de checkin


def repartition_checkin(rentals_with_known_delay):
    en_retard = est_en_retard(rentals_with_known_delay)
    probleme = est_problematique(rentals_with_known_delay)

    statut = pd.Series("À l'heure ou en avance", index=rentals_with_known_delay.index, name='statut')
    statut[en_retard] = "En retard sans problème"
    statut[probleme] = "En retard et problématique"

    comptage = (rentals_with_known_delay.groupby([rentals_with_known_delay['checkin_type'], statut]).size()
                .reset_index(name='nombre'))
    totaux = comptage.groupby('checkin_type')['nombre'].transform('sum')
    comptage['part (%)'] = (comptage['nombre'] / totaux * 100).round(1)
    comptage['libelle'] = comptage['checkin_type'] + '<br>(' + totaux.astype(str) + ' locations)'
    return comptage

# impact du délai par type de checkin


def effet_seuils_par_checkin(rentals_with_known_delay, seuils=(30, 60, 90)):
    resultats = []
    for type_checkin, groupe in rentals_with_known_delay.groupby('checkin_type'):
        probleme_total = est_problematique(groupe).sum()
        for seuil in seuils:
            bloquees = groupe[groupe['time_delta_with_previous_rental_in_minutes'] < seuil]
            resolus = est_problematique(bloquees).sum()
            resultats.append({
                'seuil': seuil, 'checkin_type': type_checkin,
                'bloquees': len(bloquees), '% bloquees': round(len(bloquees) / len(groupe) * 100, 1),
                'resolus': resolus, '% resolus': round(resolus / probleme_total * 100),
                'bloquees pour 1 resolu': round(len(bloquees) / resolus, 1),
            })
    return pd.DataFrame(resultats).sort_values(['seuil', 'checkin_type'])
