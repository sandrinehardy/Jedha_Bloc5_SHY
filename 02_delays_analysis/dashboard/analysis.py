import pandas as pd

URL_DATA = "https://full-stack-assets.s3.eu-west-3.amazonaws.com/Deployment/get_around_delay_analysis.xlsx"

def load_data():
    return pd.read_excel(URL_DATA)


def prepare_rentals(df):
    rentals_with_previous = df[df['previous_ended_rental_id'].notna()].copy()
    rentals_with_previous['previous_ended_rental_id'] = rentals_with_previous['previous_ended_rental_id'].astype(int)

    rentals = rentals_with_previous.merge(df, how='left', left_on='previous_ended_rental_id', right_on='rental_id', suffixes=('', '_previous'))
    rentals = rentals.drop(columns=[
        'delay_at_checkout_in_minutes',
        'previous_ended_rental_id_previous',
        'time_delta_with_previous_rental_in_minutes_previous',
        'rental_id_previous',
        'car_id_previous',
    ])

    rentals_with_known_delay = rentals[rentals['delay_at_checkout_in_minutes_previous'].notna()]
    return rentals_with_known_delay


def indicateurs(rentals_with_known_delay, threshold):
    rentals_with_threshold = rentals_with_known_delay[rentals_with_known_delay['time_delta_with_previous_rental_in_minutes'] >= threshold]

    en_retard = rentals_with_threshold['delay_at_checkout_in_minutes_previous'] > 0
    probleme = rentals_with_threshold['delay_at_checkout_in_minutes_previous'] > rentals_with_threshold['time_delta_with_previous_rental_in_minutes']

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

def statut_locations(rentals_with_known_delay, threshold):
    graph = rentals_with_known_delay.copy()
    graph['bloquee'] = graph['time_delta_with_previous_rental_in_minutes'] < threshold
    graph['problematique'] = graph['delay_at_checkout_in_minutes_previous'] > graph['time_delta_with_previous_rental_in_minutes']

    graph['statut'] = graph['problematique'].map({True: 'Problématique', False: 'Sans problème'}) + ' ' + graph['bloquee'].map({True: 'bloquée', False: 'non bloquée'})
    return graph

def tableau_seuils(rentals_with_known_delay):
    lignes = []

    for threshold in range(0, 721, 30):
        rentals_with_threshold = rentals_with_known_delay[rentals_with_known_delay['time_delta_with_previous_rental_in_minutes'] >= threshold]

        en_retard = rentals_with_threshold['delay_at_checkout_in_minutes_previous'] > 0
        probleme = rentals_with_threshold['delay_at_checkout_in_minutes_previous'] > rentals_with_threshold['time_delta_with_previous_rental_in_minutes']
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
