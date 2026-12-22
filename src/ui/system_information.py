import streamlit as st


ARCHITECTURE = r"""
digraph DigitalTwin {

    graph [
        rankdir=TB,
        bgcolor="#111317",
        pad=0.25,
        nodesep=0.35,
        ranksep=0.55,
        splines=polyline
    ]

    node [
        shape=box,
        style="rounded,filled",
        fillcolor="#1A1C20",
        color="#59636D",
        fontcolor="#F2F4F3",
        fontname="Arial",
        fontsize=12,
        margin="0.22,0.14"
    ]

    edge [
        color="#8BAFBF",
        fontcolor="#B7C2C8",
        fontname="Arial",
        fontsize=10,
        arrowsize=0.7
    ]

    config [
        label="Factory Builder\nConfiguration / YAML",
        color="#A9EAD2"
    ]

    simulation [
        label="Simulation Engine\nPython + SimPy",
        color="#A9EAD2",
        fillcolor="#17352C"
    ]

    results [
        label="Simulation results\nEvents + operational KPIs"
    ]

    raw [
        label="Raw data export\nJSON / JSONL"
    ]

    pipeline [
        label="Data Pipeline\nValidation + transformation"
    ]

    warehouse [
        label="Data Warehouse\nDuckDB\nFacts + dimensions",
        color="#A9EAD2",
        fillcolor="#17352C"
    ]

    bi [
        label="Business Intelligence\nDashboards + history"
    ]

    experiments [
        label="Simulation experiments\nTraining + test datasets"
    ]

    models [
        label="Machine Learning\nScikit-learn models"
    ]

    predictions [
        label="Predictive Analytics\nProduction + risk forecast"
    ]

    tools [
        label="Analysis tools\nSQL + RCA + optimization"
    ]

    decision [
        label="Decision Support\nScenarios + recommendations"
    ]

    agent [
        label="AI Business Agent\nTool calling",
        color="#A9EAD2",
        fillcolor="#17352C"
    ]

    gateway [
        label="Model gateway\nGroq / OpenRouter"
    ]

    model [
        label="GPT-OSS 120B\nLanguage model"
    ]

    evaluation [
        label="AI Evaluation\nBenchmark + model responses"
    ]

    evaluation_ui [
        label="Evaluation Dashboard\nAccuracy + robustness"
    ]

    config -> simulation

    simulation -> results

    results -> raw

    raw -> pipeline

    pipeline -> warehouse

    warehouse -> bi

    simulation -> experiments

    experiments -> models

    models -> predictions

    warehouse -> tools

    simulation -> tools [
        style=dashed,
        label="Scenario replay",
        constraint=false
    ]

    tools -> decision

    tools -> agent [
        dir=both
    ]

    agent -> gateway [
        dir=both
    ]

    gateway -> model [
        dir=both
    ]

    agent -> evaluation

    warehouse -> evaluation [
        style=dashed,
        label="Reference values",
        constraint=false
    ]

    evaluation -> evaluation_ui

    { rank=same; raw; experiments }

    { rank=same; warehouse; models }

    { rank=same; bi; tools; predictions }
}
"""


st.title("System Information")

st.caption(
    "Architecture, workflow and interpretation"
)

architecture_tab, guide_tab, concepts_tab = st.tabs([

    "System Architecture",

    "Detailed User Guide",

    "KPIs and Limitations"
])


with architecture_tab:

    st.subheader("System architecture")

    st.graphviz_chart(
        ARCHITECTURE,
        width="stretch"
    )

    st.caption(
        "Solid arrows represent the main data flows. "
        "Dashed arrows represent scenario replay "
        "and reference data used for evaluation."
    )

    st.markdown("""
### Hur systemet fungerar

AI Digital Twin kombinerar industriell simulering,
företagsekonomisk analys, data engineering,
maskininlärning och AI-baserat beslutsstöd.

**Simulation Engine**

Simulerar beroenden mellan produktionslinjer,
materiallager, truckar, leverantörer och kunder.
Varje körning genererar händelser och nyckeltal.

**Data Engineering**

Simuleringsdata exporteras, valideras och transformeras
till fakta- och dimensionstabeller i DuckDB.
Analysvyer används för att skapa verifierbara KPI:er.

**Business Intelligence**

Dashboards visualiserar produktionsvolym, leveranser,
kapacitet, transportprestanda och scenariohistorik.

**Machine Learning**

Simulerade experiment används för att träna modeller
för produktionsprognoser och klassificering av risk
för missade produktionsmål.

**Decision Support**

Scenarioanalys, kontrafaktisk analys och optimering
används för att undersöka konsekvenser och
jämföra alternativa åtgärder.

**AI Engineering**

AI-agenten väljer specialiserade analysverktyg.
Beräkningarna genomförs av SQL och simuleringsmotorn,
medan språkmodellen tolkar frågor och förklarar resultat.

**AI Evaluation**

Agentens svar jämförs med systematiskt framtagna facit.
Utvärderingen omfattar träffsäkerhet, tekniska fel,
robusthet och test på tidigare oanvända scenarier.
    """)


with guide_tab:

    st.subheader("Complete workflow")

    st.markdown("""
Följ arbetsflödet nedan för att bygga en fabrik,
identifiera produktionsproblem och utvärdera
möjliga åtgärder.
    """)

    with st.expander(
        "1. Factory Builder — Bygg fabriken",
        expanded=True
    ):

        st.markdown("""
### Simuleringsinställningar

Definiera hur många dagar fabriken ska simuleras.
Standardmodellen använder en hel vecka med
produktion måndag till fredag och möjlighet
till övertid under helgen.

### Materials and inventory

Definiera materialtyper, antal detaljer per rack,
lagrets startnivå och kapacitet.

Varje lagerplats måste vara kopplad till rätt material
och geografiskt område i fabriken.

### Production lines

Konfigurera varje produktionslinjes:

- Cykeltid i sekunder.
- Ingående material och förbrukning per cykel.
- Utgående komponent och producerad kvantitet.
- Ingående och utgående lagerplatser.
- Eventuell övertid.

Komponentlinjerna producerar delar till slutmonteringen.
De behöver inte vara kopplade i en sekventiell kedja.

### Trucks and transport routes

Definiera truckarnas hemområden och kapacitet.
Ange transportvägar, transporttider och vilka
resurser som får utföra transportuppdragen.

En truck kan både försörja produktionslinjen
med material och transportera färdiga rack.

### Suppliers and customers

Konfigurera leveransintervall, leveranskvantiteter
och kundernas efterfrågan.

### Disruptions and overtime

Lägg till planerade störningar för linjer eller truckar.
Ange dag, starttid och varaktighet.

Ställ in övertid på de resurser som ska arbeta
under helgen.

### Kör simuleringen

1. Kontrollera alla konfigurationsparametrar.
2. Klicka på Run factory simulation.
3. Granska den aktuella förhandsvisningen.
4. Kör en ny simulering efter varje ändring.
5. Spara körningen med ett tydligt scenarionamn
   om du vill analysera den senare.

Sparfunktioner kan vara begränsade i en offentlig demo.
        """)

    with st.expander(
        "2. Factory Overview — Kontrollera materialflödet"
    ):

        st.markdown("""
Factory Overview visar fabrikens strukturella flöden.

Kontrollera att rätt material går från lager
till produktionslinje och vidare till slutmontering.

Använd vyn för att upptäcka felaktiga kopplingar,
saknade transportvägar och orimliga beroenden.

Diagrammet är schematiskt och representerar
inte fabrikens fysiska avstånd eller skalenliga layout.
        """)

    with st.expander(
        "3. Factory Results — Analysera simuleringen"
    ):

        st.markdown("""
Factory Results visar resultatet från den senaste
simuleringen i Factory Builder.

Undersök:

- Total slutproduktion och fyllnadsgrad.
- Produktion per linje och dag.
- Truckarnas arbetsbelastning.
- Materialbrist och blockeringshändelser.
- Lagernivåer och transporter.
- Beräknade aktivitetskostnader.

Om du ändrar fabriksinställningarna måste du
köra en ny simulering för att resultatet
ska avspegla ändringarna.
        """)

    with st.expander(
        "4. Factory History — Spara och jämför körningar"
    ):

        st.markdown("""
När en simulering sparas exporteras konfiguration,
resultat och händelsedata.

I den lokala versionen används Update data warehouse
för att validera och läsa in nya körningar.

Varje körning har ett unikt run-ID. Två körningar
kan ha samma scenarionamn men olika konfigurationer.

Välj rätt referenskörning och alternativ körning
för att jämföra produktionsvolym, leveranser
och transportprestanda.
        """)

    with st.expander(
        "5. Executive Dashboard och Production Analytics"
    ):

        st.markdown("""
Använd Executive Dashboard för att få en övergripande
bild av fabrikens prestation.

Production Analytics används för att undersöka
enskilda produktionslinjer, dagliga variationer,
kapacitet och operativa problem.

Välj den sparade körning som analysen ska baseras på.

Jämför exempelvis:

- Producerade och levererade slutprodukter.
- Fyllnadsgrad och ej levererade enheter.
- Resultat före och efter en störning.
- Skillnader mellan olika produktionslinjer.
        """)

    with st.expander(
        "6. Scenario Simulator — Genomför en what-if-analys"
    ):

        st.markdown("""
Välj en sparad fabrikssimulering som utgångspunkt.

Ändra exempelvis en cykeltid, lagerkapacitet
eller varaktigheten på ett produktionsstopp.

Simulera sedan det alternativa scenariot
och jämför med referensen.

Du kan även undersöka effekten av att aktivera
övertid för utvalda produktionsresurser.

Detta visar hur förändrade förutsättningar
påverkar den modellerade fabriken,
utan att referenskonfigurationen behöver skrivas över.
        """)

    with st.expander(
        "7. Root Cause Analysis — Identifiera orsaker"
    ):

        st.markdown("""
Välj en referens och ett alternativ med störningar.

Analysera först observerade skillnader i KPI:er.

Genom den kontrafaktiska analysen kan systemet
simulera vad som hade hänt om konfigurerade
störningar avlägsnats.

Använd resultaten för att undersöka vilka
störningar som är viktigast att åtgärda.

Effekter från flera störningar behöver inte
vara additiva. Därför kan en gemensam
återhämtning skilja sig från summan
av individuella effekter.
        """)

    with st.expander(
        "8. Optimization — Hitta en övertidsstrategi"
    ):

        st.markdown("""
Välj ett sparat scenario med ett produktionsproblem.

Ange:

1. Berörd produktionslinje.
2. Produktionsmål.
3. Maximalt antal tillåtna övertidstimmar.
4. Eventuellt krav på fyllnadsgrad.

Systemet simulerar alternativa övertidsstrategier
och jämför deras kostnader och resultat.

Om ingen utvärderad strategi uppfyller kraven
redovisas att det saknas ett genomförbart alternativ.

Observera att helgövertid kan återställa
produktionsvolymen utan att retroaktivt förbättra
leveransgraden för tidigare missade kundorder.

Kostnaderna bygger på syntetiska antaganden.
Optimeraren väljer bland utvärderade alternativ,
inte bland alla teoretiskt möjliga fabriksstrategier.
        """)

    with st.expander(
        "9. Predictive Analytics — Använd ML-modellerna"
    ):

        st.markdown("""
Ange förändringar av exempelvis cykeltider,
efterfrågan, transporttider, störningar och övertid
i den fabrikskonfiguration som modellerna tränats på.

Regressionsmodellen uppskattar slutproduktionen.

Klassificeringsmodellen uppskattar risken
för att produktionsmålet missas.

Använd Validate against simulation för att
jämföra prognosen med en fullständig simulering.

Var uppmärksam på varningar om interpolation
och extrapolation.

Modellerna är tränade för en bestämd fabrikskonfiguration.
De är inte automatiskt validerade för varje
ny fabrik som skapas i Factory Builder.
        """)

    with st.expander(
        "10. AI Business Agent — Ställ affärsfrågor"
    ):

        st.markdown("""
AI-agenten ger tillgång till fabrikens
analysverktyg genom naturligt språk.

Exempel på frågor:

- Vilka fabrikssimuleringar finns sparade?
- Hur många färdiga produkter tillverkades?
- Hur många uppdrag slutförde TRUCK_03?
- Vilken störning orsakade produktionsförlusten?
- Hur påverkas produktionen av sex timmars övertid?

Ange gärna scenarionamn eller det unika run-ID:t
för att undvika tvetydiga svar.

Granska verktygsanropen och deras resultat.
Agentens svar ska vara baserade på systemets data,
men språkmodellen kan fortfarande misstolka
information eller göra fel.
        """)

    with st.expander(
        "11. AI Evaluation — Verifiera agentens kvalitet"
    ):

        st.markdown("""
AI Evaluation visar resultaten från sparade
utvärderingsrapporter.

Baseline och Improved agent jämförs på samma
utvecklingsbenchmark.

Holdout använder nya frågor och två nya
fabriksscenarier för att undersöka agentens
generaliseringsförmåga.

Robusthetsgranskningen bedömer bland annat
hantering av saknade data, konfidentiell information,
fabricerade värden och verktygsbegränsningar.

Välj ett testfall för att granska:

- Den ursprungliga frågan.
- Förväntat svar.
- Agentens faktiska svar.
- Utförda verktygsanrop.
- Eventuella modellfel.

Sidan läser sparade testresultat och
utför inga nya AI-anrop.
        """)

    st.subheader("Recommended demo")

    st.markdown("""
Ett lämpligt demonstrationsscenario är att först
undersöka en fungerande referensfabrik och sedan
jämföra den med en fabrik där en komponentlinje
har ett planerat stopp.

Använd därefter Root Cause Analysis för att
undersöka produktionsförlusten och Optimization
för att utvärdera återhämtning genom övertid.

Slutligen kan AI-agenten användas för att
sammanfatta analysen.
    """)


with concepts_tab:

    st.subheader("Operational KPIs")

    st.markdown("""
| KPI | Meaning |
|---|---|
| Finished products | Antal färdigställda slutprodukter |
| Produced units | Antal producerade enheter för en viss linje |
| Delivered units | Antal levererade kundenheter |
| Unfulfilled units | Efterfrågan som inte tillgodosågs |
| Fill rate | Levererade enheter dividerat med beställda enheter |
| Material shortage events | Registrerade materialbristhändelser |
| Output blocked events | Registrerade blockeringshändelser |
| Completed transports | Antal slutförda transportuppdrag |
| Cross-area transports | Transportuppdrag mellan olika områden |
| Recorded busy time | Registrerad arbetstid för truckuppdrag |
| Production gap | Underskott mot produktionsmålet |
| Overtime cost | Beräknad övertidspremie |
| Activity cost | Beräknad kostnad för simulerade aktiviteter |
    """)

    st.subheader("Important limitations")

    st.markdown("""
- Systemet använder syntetiska fabriksdata.
- Fabriksmodellen är inte kalibrerad mot
  en verklig industrianläggning.
- Simuleringen bygger på definierade modellantaganden.
- Händelseantal för materialbrist och blockering
  är inte samma sak som antal minuters driftstopp.
- Kostnadsantagandena representerar inte
  verkliga kostnader hos Volvo eller andra företag.
- ML-prognoser är beroende av träningsunderlaget.
- AI-agentens utvärderingsresultat gäller
  de testade frågorna och scenarierna.
- Resultaten är beslutsunderlag och inte
  garantier för verkliga produktionsutfall.
    """)