# Bloc 5 - Projet Getaround 🚗

Projet de deploiement autour de Getaround, en deux parties :
- **prediction du prix de location** d'une voiture, avec un modele de machine learning expose par une API ;
- **analyse des retards** au retour des voitures, pour aider le product manager a choisir un delai minimum entre deux locations.

## En ligne

- Dashboard (prediction de prix et delais entre deux locations) : https://sandrine-dsfs36-getaround-dashboard.hf.space
- API de prediction de prix : https://sandrine-dsfs36-getaround-api.hf.space (documentation : `/docs`)
- Serveur MLflow (suivi des modeles) : https://sandrine-dsfs36-getaround-mlflow.hf.space
- Vidéo de démo : https://drive.google.com/file/d/1ZP_90Ok3frzJRvKzFHIMZupo0dlvPaqh/view?usp=sharing

## Architecture

![Architecture du projet : données, machine learning, applications et utilisateurs](docs/architecture.png)

- **Données** : les fichiers Excel (retards) et CSV (prix) sont stockés sur le S3 de Jedha.
- **Machine Learning** : `train.py` entraîne les modèles en local et les enregistre dans MLflow (artefacts sur S3, registre sur Neon DB). Le modèle « production » est ensuite chargé par l'API.
- **Applications** : l'API de prix (FastAPI) et le dashboard (Streamlit) sont déployés sur Hugging Face. Le dashboard envoie les données de la voiture à l'API et affiche le prix suggéré ; il lit directement les données de retards pour aider au choix du délai.
- **Utilisateurs** : le loueur de voiture obtient un prix suggéré, le product manager choisit le délai minimum entre deux locations.

## Structure du repo

```
repo_bloc5/
├── 01_rental_price_prediction/   prediction du prix de location
│   ├── data/                     donnees sur les prix
│   ├── sandbox.ipynb             EDA et premiers essais de modeles
│   ├── train.py                  entrainement des modeles et enregistrement dans MLflow
│   └── api/                      API FastAPI, deployee sur Hugging Face
│       ├── app.py                code de l'API (endpoint /predict)
│       ├── Dockerfile            image Docker de l'API
│       └── test.json             exemple de donnees pour tester l'API
├── 02_delays_analysis/           analyse des retards
│   ├── data/                     donnees des retards
│   ├── eda_and_tests.ipynb       EDA des retards et choix du delai minimum
│   └── dashboard/                dashboard Streamlit
│       ├── app.py                pages du dashboard (prediction de prix et delais)
│       ├── analysis.py           calculs utilises par le dashboard
│       └── Dockerfile            image Docker du dashboard
└── mlflow_space/                 serveur MLflow deploye sur Hugging Face
    └── Dockerfile                image Docker du serveur MLflow
```

## Données

Pour récupérer les données, télécharger les fichiers suivants et les placer chacun dans le dossier `data/` indiqué :

- Prix de location : https://full-stack-assets.s3.eu-west-3.amazonaws.com/Deployment/get_around_pricing_project.csv
  -> `01_rental_price_prediction/data/`
- Analyse des retards : https://full-stack-assets.s3.eu-west-3.amazonaws.com/Deployment/get_around_delay_analysis.xlsx
  -> `02_delays_analysis/data/`
