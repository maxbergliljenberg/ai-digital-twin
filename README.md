
# AI Digital Twin
### Intelligent Supply Chain System

En simuleringsbaserad digital tvilling för industriella
produktions- och materialflöden. Projektet kombinerar Business
Intelligence, Data Engineering, maskininlärning, optimering
och agentbaserad AI i ett gemensamt beslutsstödsystem.

Utvecklat av Max B Liljenberg.

## Syfte

Systemet är utvecklat för att undersöka hur förändringar
i produktion, materialförsörjning och internlogistik påverkar
en fabriks operativa och ekonomiska resultat.

Användaren kan modellera en fabrik, analysera störningar,
jämföra scenarier och identifiera kostnadseffektiva åtgärder
för att uppnå produktionsmål.

All fabriksdata är syntetisk.

## Funktionalitet

| Modul | Funktion |
|---|---|
| Executive Dashboard | Övergripande produktions- och leverans-KPI:er |
| Factory Builder | Konfigurering av produktionslinjer, lager, truckar och materialflöden |
| Factory Overview | Visualisering av fabrikens struktur och materialflöden |
| Factory Results | Detaljerade simuleringsresultat och ekonomiska nyckeltal |
| Production Analytics | Analys av produktion, materialbrist och blockerade flöden |
| Factory History | Historiska simuleringar och scenariojämförelser |
| Scenario Simulator | Simulering av förändringar och produktionsstörningar |
| Root Cause Analysis | Diagnostisk och kontrafaktisk analys av avvikelser |
| Optimization | Utvärdering av övertidsstrategier och produktionsmål |
| Predictive Analytics | ML-baserad produktionsprognos och riskklassificering |
| AI Business Agent | Naturligt språk, verktygsanrop och verksamhetsanalys |
| AI Evaluation | Dokumenterad utvärdering av AI-agentens prestanda |
| System Information | Systemarkitektur och detaljerad användarguide |
| User Guide | Introduktion till applikationens funktioner |

## Systemarkitektur

```mermaid
flowchart TD
    A[Factory Configuration] --> B[Simulation Engine]
    B --> C[Raw Simulation Events]
    C --> D[Validation and ETL Pipeline]
    D --> E[DuckDB Data Warehouse]
    E --> F[Analytics and KPIs]
    F --> G[Streamlit Dashboards]
    B --> H[Simulation Experiments]
    H --> I[Machine Learning]
    I --> G
    B --> J[Optimization and Diagnostics]
    J --> G
    E --> K[AI Business Agent]
    J --> K
    K --> G
```

## Teknisk stack

- **Python** – systemlogik och databearbetning
- **SimPy** – diskret händelsesimulering
- **DuckDB och SQL** – datalager och analytiska datamodeller
- **Pandas och NumPy** – databearbetning
- **Scikit-learn** – regression och klassificering
- **Streamlit och Plotly** – interaktivt beslutsstöd
- **Graphviz** – visualisering av systemstruktur
- **GPT-OSS 120B** – AI-agent med verktygsanrop
- **OpenRouter och Groq** – modellåtkomst och inferens
- **Pytest** – automatiserad testning

## Exempel på affärsanalys

En produktionsstörning på LINE_02 skapar ett underskott
mot fabrikens produktionsmål.

| KPI | Referens | Störning | Optimerad övertid |
|---|---:|---:|---:|
| Färdiga produkter | 1800 | 1724 | 1814 |
| Fill rate | 100 % | 96,89 % | 96,89 % |
| Produktionsunderskott | 0 | 76 | 0 |
| Lördagsövertid | 0 h | 0 h | 6 h |

Optimeringen identifierar sex timmars övertid för den fulla
fabriksstrategin som det mest kostnadseffektiva genomförbara
alternativet bland de undersökta strategierna, givet ett
produktionsmål på 1800 enheter och minst 95 % fill rate.

Övertiden återställer produktionsmålet men kompenserar inte
för redan missade kundleveranser.

## Data Engineering

Systemet innehåller en flerstegspipeline:

1. Export av råa simuleringshändelser.
2. Datakvalitetskontroller och validering.
3. Inläsning i datalagret.
4. Transformering till staging.
5. Konstruktion av fakta- och dimensionstabeller.
6. Beräkning och avstämning av KPI:er.
7. Framställning av operativa analysmodeller.

Den senaste validerade datamängden omfattar åtta
simuleringskörningar och 150 514 händelser.

## Maskininlärning

Produktionsmodellerna baseras på 300 unika syntetiska
simuleringsexperiment, uppdelade i tränings- och testdata.

Random Forest valdes som regressionsmodell efter
jämförelse med alternativa modeller.

| Utvärdering | MAE, färdiga produkter |
|---|---:|
| Ordinarie testdata | 0,12 |
| Nya kombinationer inom experimentdesignen | 0,12 |
| Interpolation | 12,56 |
| Extrapolation | 16,58 |

Stressutvärderingen visar att prognosernas precision
försämras utanför de ursprungliga parameternivåerna.

Fullständig simulering används därför för att verifiera
prognoser vid behov.

## AI-agent och utvärdering

AI Business Agent använder GPT-OSS 120B med
fabriksanpassade analysverktyg.

Agenten kan hämta KPI:er, jämföra simuleringar, genomföra
diagnostik och utvärdera alternativa övertidsstrategier.

| Utvärdering | Resultat |
|---|---:|
| Ursprunglig agent, strukturerade frågor | 46/90 (51,11 %) |
| Förbättrad agent, strukturerade frågor | 85/90 (94,44 %) |
| Holdout-test | 30/30 (100 %) |
| Robusthetsbedömning | 9/10 (90 %) |

Förbättringen motsvarar 43,33 procentenheter på det
strukturerade benchmarktestet.

Den förbättrade utvärderingen omfattade totalt 100
frågor, varav 90 bedömdes automatiskt och 10 genom
AI-assisterad, manuellt godkänd bedömning.

Holdout-testet omfattar tidigare oanvända frågor och
nya syntetiska simuleringar inom samma fabriksmodell.

## Testning

Projektet omfattar 489 godkända automatiserade tester
vid den senaste fullständiga testkörningen.

Testområden inkluderar:

- Simuleringslogik
- Produktions- och transportflöden
- Lager- och materialhantering
- Datakvalitet och ETL
- KPI-beräkningar
- Maskininlärning
- Optimering
- AI-verktyg och agentlogik
- Begränsningar för offentligt demoläge

## Lokal installation

Python 3.12 rekommenderas.

Installera projektets beroenden från projektets huvudmapp:

```bash
python -m pip install -r requirements.txt
```

För att använda AI Business Agent, skapa en lokal
`.env`-fil:

```dotenv
OPENROUTER_API_KEY=your_api_key
```

API-nyckeln får inte publiceras i versionshanteringen.

Starta applikationen:

```bash
python -m streamlit run app.py
```

Kör testsviten:

```bash
python -m pytest -q
```

Datalagret finns på:

```text
data/factory/factory_twin.duckdb
```

Om exporterade simuleringskörningar finns tillgängliga
kan datalagret byggas med:

```bash
python -m src.pipeline.run_factory_pipeline
```

## Public Demo Mode

Applikationen har ett separat offentligt demoläge
som aktiveras med miljövariabeln `PUBLIC_DEMO=1`.

Demoläget begränsar skrivning till det gemensamma
datalagret, fabriksstorlek, övertidsoptimering och
AI-användning.

Den lokala utvecklingsmiljön behåller full funktionalitet.

## Avgränsningar

Projektet använder en syntetisk fabriksmodell och är
inte anslutet till en verklig fabrik.

Ekonomiska antaganden, produktionsvolymer och
transportparametrar är konstruerade för analysändamål.

Utvärderingsresultaten visar systemets prestanda inom
de undersökta simuleringsscenarierna. De ska inte
tolkas som verifierad precision eller riskbedömning
i verklig industriell drift.

## Utvecklare

**Max B Liljenberg**

Företagsekonomi med inriktning Business Intelligence.

Intresseområden: Business Intelligence, Data Analytics,
Artificial Intelligence och Supply Chain Management.
