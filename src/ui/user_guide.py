import streamlit as st

from src.ui.page_help import PAGE_HELP


st.title("User Guide")

st.caption(
    "AI Digital Twin – Intelligent Supply Chain System"
)


st.subheader("Om systemet")

st.write(
    """
    AI Digital Twin är ett industriellt beslutsstödsystem
    som kombinerar diskret händelsesimulering, Business
    Intelligence, Data Engineering, Machine Learning
    och verksamhetsnära optimering.

    Användaren kan konfigurera en egen fabrik, simulera
    verksamheten och undersöka vilka konsekvenser olika
    beslut och störningar får för produktion, logistik
    och ekonomi.
    """
)


st.info(
    """
    Samtliga verksamhetsdata är syntetiska.

    Projektet använder inte konfidentiell företagsdata
    eller en validerad modell av en specifik verklig fabrik.
    """
)


st.divider()

st.subheader("Kom igång")


steps = [

    (
        "1. Factory Builder",

        "Konfigurera fabriken och genomför en simulering."
    ),

    (
        "2. Factory Overview",

        "Undersök fabrikens struktur och materialflöden."
    ),

    (
        "3. Factory Results",

        "Analysera produktion, transporter, lager och ekonomi."
    ),

    (
        "4. Factory History",

        "Spara simuleringar och uppdatera Data Warehouse."
    ),

    (
        "5. Root Cause Analysis",

        "Undersök avvikelser och möjliga orsaker."
    ),

    (
        "6. Optimization",

        "Utvärdera alternativa återhämtningsstrategier."
    )
]


for title, description in steps:

    with st.container(border=True):

        st.markdown(
            f"**{title}**"
        )

        st.write(description)


st.divider()

st.subheader("Applikationens funktioner")


for page, information in PAGE_HELP.items():

    if page == "User Guide":

        continue

    with st.expander(page):

        st.markdown("**Syfte**")

        st.write(
            information["purpose"]
        )

        st.markdown("**Så använder du funktionen**")

        st.write(
            information["action"]
        )


st.divider()

st.subheader("Centrala begrepp")


glossary = {

    "Fill rate": (

        "Andelen beställda enheter som faktiskt "
        "levererats till kunden."
    ),

    "Production gap": (

        "Antalet produkter som saknas för "
        "att uppnå produktionsmålet."
    ),

    "Capacity utilization": (

        "Utnyttjandet av tillgänglig produktionskapacitet "
        "enligt den aktuella KPI-definitionen."
    ),

    "Material shortage": (

        "En registrerad situation där produktionen "
        "inte kan fortsätta på grund av materialbrist."
    ),

    "Output blocked": (

        "En registrerad situation där produktionen "
        "måste vänta på ledig utgående lagerkapacitet."
    ),

    "Cross-area support": (

        "Transportuppdrag där en truck hjälper till "
        "utanför sitt ordinarie hemområde."
    ),

    "Activity cost": (

        "Beräknade kostnader för materialförbrukning, "
        "produktion, transporter och övertid. "
        "Måttet är inte samma sak som fullständig COGS."
    ),

    "Model risk score": (

        "Maskininlärningsmodellens predikterade "
        "sannolikhet för att produktionsmålet missas "
        "i ett syntetiskt scenario."
    ),

    "Counterfactual analysis": (

        "En kontrollerad alternativ simulering där en "
        "störning elimineras medan övriga förutsättningar "
        "behålls."
    )
}


for term, explanation in glossary.items():

    with st.expander(term):

        st.write(explanation)


st.divider()

st.subheader("Begränsningar")

st.markdown(
    """
    - Resultaten bygger på syntetiska simuleringar.
    - Machine Learning-modellerna är tränade på
      referensfabriken och inte godtyckliga fabrikstopologier.
    - Modellernas risksannolikheter är inte kalibrerade
      realvärldssannolikheter.
    - Optimeringen rekommenderar det bästa genomförbara
      alternativet bland de undersökta strategierna.
    - Störningsanalyser visar effekter inom simuleringsmodellen,
      inte bevisade samband i en verklig fabrik.
    """
)


st.divider()

st.caption(
    "Developed by Max B Liljenberg"
)