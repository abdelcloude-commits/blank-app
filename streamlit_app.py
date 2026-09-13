import streamlit as st
import pandas as pd
from datetime import datetime, date
from zoneinfo import ZoneInfo
import astro_calc

st.set_page_config(
    page_title="Ingress Zodiacaux - Heure de New York",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F3F4F6;
        border-radius: 8px;
        padding: 12px;
        border-left: 4px solid #2563EB;
    }
    .stTable {
        font-size: 0.95rem;
    }
    </style>
""", unsafe_allow_html=True)

# Title Header
st.markdown('<div class="main-header">🌌 Ingress Astronomiques — Heure de New York (NY)</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Dates et heures d\'entrée des astres au début du zodiaque (0° Bélier) et dans les signes du zodiaque.</div>', unsafe_allow_html=True)

# Sidebar Configuration
st.sidebar.header("⚙️ Paramètres de Calcul")

# Presets for Date Range
today = date.today()
current_year = today.year

preset = st.sidebar.selectbox(
    "📅 Période prédéfinie",
    [
        f"Année {current_year}",
        f"Année {current_year + 1}",
        "12 prochains mois",
        "Personnalisée"
    ]
)

if preset == f"Année {current_year}":
    default_start = date(current_year, 1, 1)
    default_end = date(current_year, 12, 31)
elif preset == f"Année {current_year + 1}":
    default_start = date(current_year + 1, 1, 1)
    default_end = date(current_year + 1, 12, 31)
elif preset == "12 prochains mois":
    default_start = today
    default_end = date(current_year + 1, today.month, min(today.day, 28))
else:
    default_start = date(current_year, 1, 1)
    default_end = date(current_year, 12, 31)

col_d1, col_d2 = st.sidebar.columns(2)
start_date = col_d1.date_input("Date de début", value=default_start)
end_date = col_d2.date_input("Date de fin", value=default_end)

if start_date > end_date:
    st.sidebar.error("La date de début doit être antérieure ou égale à la date de fin.")

# Zodiac Sign Filtering Mode
sign_mode = st.sidebar.radio(
    "🎯 Mode de filtrage des signes",
    [
        "Début du Zodiaque uniquement (0° Bélier)",
        "Tous les signes du zodiaque (0° de chaque signe)",
        "Signe spécifique"
    ]
)

filter_degree = None
selected_specific_sign = None

if sign_mode == "Début du Zodiaque uniquement (0° Bélier)":
    filter_degree = 0
elif sign_mode == "Signe spécifique":
    sign_names = [z["name"] for z in astro_calc.ZODIACS]
    selected_specific_sign = st.sidebar.selectbox("Choisir le signe", sign_names)
    selected_sign_obj = next(z for z in astro_calc.ZODIACS if z["name"] == selected_specific_sign)
    filter_degree = selected_sign_obj["deg"]

# Planet / Celestial Body Selection
st.sidebar.subheader("🪐 Sélection des Astres")

all_bodies = list(astro_calc.BODIES.keys())

col_b1, col_b2 = st.sidebar.columns(2)
if col_b1.button("Tout sélectionner", use_container_width=True):
    st.session_state["selected_bodies"] = all_bodies
if col_b2.button("Sans la Lune", use_container_width=True):
    st.session_state["selected_bodies"] = [b for b in all_bodies if b != "Lune"]

if "selected_bodies" not in st.session_state:
    # Default without Moon to keep main list clean, user can enable Moon easily
    st.session_state["selected_bodies"] = [b for b in all_bodies if b != "Lune"]

selected_bodies = st.sidebar.multiselect(
    "Astres à inclure :",
    options=all_bodies,
    default=st.session_state["selected_bodies"]
)

# Main Navigation Tabs
tab1, tab2, tab3 = st.tabs([
    "📅 Entrées dans les Signes (New York)",
    "🪐 Positions Actuelles à New York",
    "ℹ️ Explications & Aide"
])

with tab1:
    if not selected_bodies:
        st.warning("Veuillez sélectionner au moins un astre dans la barre latérale.")
    elif start_date > end_date:
        st.warning("Veuillez choisir une plage de dates valide.")
    else:
        with st.spinner("Calcul des ingress astronomiques en cours..."):
            ingresses = astro_calc.find_ingresses(
                body_names=selected_bodies,
                start_dt=datetime.combine(start_date, datetime.min.time()),
                end_dt=datetime.combine(end_date, datetime.max.time()),
                filter_sign_deg=filter_degree
            )

        if not ingresses:
            st.info("Aucune entrée détectée pour les critères et la période sélectionnés.")
        else:
            df_ingresses = pd.DataFrame(ingresses)

            # Key Metrics
            m_col1, m_col2, m_col3 = st.columns(3)
            m_col1.metric("Total des événements", len(ingresses))

            # Find next upcoming ingress relative to current NY time
            now_ny = datetime.now(ZoneInfo("America/New_York"))
            upcoming = [ing for ing in ingresses if ing["_dt_ny"] >= now_ny]

            if upcoming:
                next_event = upcoming[0]
                m_col2.metric(
                    "Prochaine entrée (NY)",
                    f"{next_event['Astre']} ➔ {next_event['Signe Entré']}",
                    delta=next_event["Date & Heure New York"]
                )
            else:
                m_col2.metric("Prochaine entrée", "Aucune dans la période restante")

            m_col3.metric("Fuseau horaire principal", "New York (EST/EDT)")

            st.divider()

            # Search / Filter inside results
            col_s1, col_s2 = st.columns([2, 1])
            search_query = col_s1.text_input("🔍 Rechercher dans le tableau (ex: Vénus, Bélier, Direct, Rétrograde...)", "")

            # Prepare display dataframe
            display_cols = [
                "Astre", "Signe Entré", "Degré Entrée",
                "Date & Heure New York", "Date & Heure UTC", "Mouvement"
            ]

            df_display = df_ingresses[display_cols].copy()

            if search_query:
                q = search_query.lower()
                mask = df_display.apply(lambda row: row.astype(str).str.lower().str.contains(q).any(), axis=1)
                df_display = df_display[mask]

            st.subheader(f"📋 Résultats des calculs ({len(df_display)} ligne(s))")

            st.dataframe(
                df_display,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Astre": st.column_config.TextColumn("Astre", width="medium"),
                    "Signe Entré": st.column_config.TextColumn("Signe Entré", width="medium"),
                    "Degré Entrée": st.column_config.TextColumn("Degré", width="medium"),
                    "Date & Heure New York": st.column_config.TextColumn("Date & Heure (New York)", width="large"),
                    "Date & Heure UTC": st.column_config.TextColumn("Date & Heure (UTC)", width="large"),
                    "Mouvement": st.column_config.TextColumn("Mouvement", width="small")
                }
            )

            # Export Options
            csv_data = df_display.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Télécharger les résultats en CSV",
                data=csv_data,
                file_name=f"ingress_zodiaque_NY_{start_date}_{end_date}.csv",
                mime="text/csv",
                use_container_width=False
            )

with tab2:
    st.subheader("🪐 Positions Planétaires Actuelles à New York")
    df_pos, dt_ny = astro_calc.get_current_positions()

    st.write(f"**Date et heure de New York :** `{dt_ny.strftime('%Y-%m-%d %H:%M:%S %Z')}`")

    st.dataframe(
        df_pos,
        use_container_width=True,
        hide_index=True
    )

with tab3:
    st.subheader("ℹ️ À propos de l'application")
    st.markdown("""
    ### 🎯 Début du Zodiaque vs Entrées dans les Signes
    - **Le Début du Zodiaque (0° Bélier) :** Correspond au point vernal (équinoxe de printemps dans l'hémisphère nord). C'est le point de départ zéro du zodiaque tropical (0° 00' 00" du Bélier).
    - **Entrées dans tous les signes :** Chaque signe du zodiaque s'étend sur 30°. L'application calcule l'instant précis où le centre géocentrique de l'astre franchit la frontière de 0° de chaque signe.

    ### 🏙️ Fuseau Horaire de New York (America/New_York)
    - Tous les calculs astronomiques sont initialement effectués en **Temps Universel (UTC)** via la bibliothèque scientifique **Swiss Ephemeris**.
    - Les heures sont automatiquement converties selon le fuseau horaire de **New York**, en gérant le changement d'heure d'été (**EDT - UTC-4**) et d'heure d'hiver (**EST - UTC-5**).

    ### 🔄 Mouvement Direct et Rétrograde
    - **Direct :** L'astre avance dans l'ordre naturel des signes (ex. Poissons ➔ Bélier ➔ Taureau).
    - **Rétrograde :** Du point de vue terrestre, l'astre semble reculer (ex. Bélier ➔ Poissons). L'application indique la direction du mouvement au moment exact de la traversée de la frontière.
    """)

st.caption("Calculs astronomiques propulsés par Swiss Ephemeris. Heures présentées en fuseau horaire local de New York (EST/EDT).")
