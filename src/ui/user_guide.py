
import streamlit as st


st.title("User Guide")

st.caption(
    "En steg-för-steg-guide för att använda AI Digital Twin."
)


st.markdown("""
Du behöver inga förkunskaper inom programmering,
simulering eller dataanalys för att använda applikationen.

Guiden visar hur du kan gå från att förstå fabrikens nuläge
till att identifiera problem och utvärdera olika lösningar.

Alla exempel bygger på fabrikens standardkonfiguration.
""")

st.divider()


# STEG 1

st.header("Steg 1 – Förstå fabriken")

st.markdown("""
Börja med att undersöka hur fabriken fungerar under normala
produktionsförhållanden.

1. Öppna **Executive Dashboard** i sidomenyn.
2. Välj scenariot `reference`.
3. Undersök följande nyckeltal:

| Nyckeltal | Förväntat resultat | Betydelse |
|---|---:|---|
| Finished products | 1 800 | Antal färdiga bilar |
| Completed transports | 1 092 | Genomförda interna transporter |
| Fill rate | 100 % | Andel av kundernas efterfrågan som levererats |

Öppna därefter **Factory Overview** för att se hur
produktionslinjer, lager, truckar och materialflöden är
sammankopplade.
""")

st.divider()


# STEG 2

st.header("Steg 2 – Ändra produktionskapaciteten")

st.markdown("""
Undersök vad som händer om slutmonteringen arbetar långsammare.

1. Öppna **Factory Builder** med fabriken i standardkonfiguration.
2. Scrolla till **Production Lines**.
3. Leta upp raden `ASSEMBLY_01`.
4. Ändra **Cycle time (seconds)** från `240` till `270`.
5. Klicka på **Apply production configuration**.
6. Scrolla till **Simulation preview**.
7. Klicka på **Run factory simulation**.
""")

col1, col2 = st.columns(2)

col1.metric(
    "Finished products",
    "1 600",
    "-200"
)

col2.metric(
    "Fill rate",
    "90 %",
    "-10 procentenheter"
)

st.markdown("""
Ovan visas det förväntade resultatet när övriga
fabriksparametrar är oförändrade.

Öppna **Factory Results** för att undersöka resultatet
mer detaljerat, inklusive produktion, transporter, lager
och ekonomiska nyckeltal.
""")

st.info(
    "När varje bil tar 30 sekunder längre att montera "
    "minskar fabrikens slutproduktion med 200 bilar "
    "i detta scenario."
)

st.markdown("""
Innan du går vidare, återställ monteringslinjens cykeltid
till `240` sekunder och klicka på
**Apply production configuration**.
""")

st.divider()


# STEG 3

st.header("Steg 3 – Undersök en produktionsstörning")

st.markdown("""
Jämför en normal produktionsvecka med en vecka där
fabriken drabbas av ett produktionsstopp.

1. Öppna **Factory History**.
2. Välj `reference` som referensscenario.
3. Välj `disruption_test` som alternativt scenario.
4. Undersök skillnaderna i produktion och leveranser.

| Nyckeltal | Referens | Störning |
|---|---:|---:|
| Färdiga produkter | 1 800 | 1 724 |
| Fill rate | 100 % | 96,89 % |
| Ej levererade enheter | 0 | 56 |

För att undersöka orsaken:

1. Öppna **Root Cause Analysis**.
2. Välj samma två scenarier.
3. Klicka på **Run root cause analysis**.
4. Undersök vilka resurser och störningar som påverkar
   produktionsresultatet.
""")

st.info(
    "I detta scenario har ett produktionsstopp på "
    "480 minuter i LINE_02 bidragit till att "
    "slutproduktionen minskat med 76 bilar."
)

st.divider()


# STEG 4

st.header("Steg 4 – Hitta en lösning på problemet")

st.markdown("""
Använd optimeringsmodulen för att undersöka hur fabriken
kan återställa produktionsmålet genom övertid.

1. Öppna **Optimization**.
2. Välj scenariot `disruption_test`.
3. Ange följande inställningar:

| Inställning | Värde |
|---|---|
| Affected production line | LINE_02 |
| Production target | 1800 |
| Maximum Saturday overtime (hours) | 8 |
| Require minimum fill rate | Kryssa i |
| Minimum fill rate (%) | 95 |

4. Klicka på **Optimize overtime**.
5. Vänta tills optimeringen är färdig.
""")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Rekommenderad övertid",
    "6 timmar"
)

col2.metric(
    "Finished products",
    "1 814"
)

col3.metric(
    "Fill rate",
    "96,89 %"
)

st.markdown("""
Det förväntade resultatet är sex timmars övertid enligt
strategin för hela fabriken.

Produktionsmålet uppnås med ett överskott på 14 bilar.
Redan missade kundleveranser innebär däremot att fill rate
inte återställs till 100 procent.

Testa därefter att höja **Minimum fill rate (%)** till `100`
och kör optimeringen igen.

Systemet ska då visa att ingen av de undersökta strategierna
uppfyller samtliga krav.
""")

st.divider()


# STEG 5

st.header("Steg 5 – Använd AI Business Agent")

st.markdown("""
AI-assistenten gör det möjligt att analysera fabriken
genom att ställa frågor på vanligt språk.

1. Öppna **AI Business Agent**.
2. Välj en fråga under **Example question**, eller skriv
   en egen fråga.
3. Klicka på **Run analysis**.
4. Läs resultatet och undersök vilka analysverktyg
   assistenten har använt.
""")

st.subheader("Exempel på frågor")

questions = [

    "Vilka sparade fabrikssimuleringar finns tillgängliga?",

    "Jämför antalet färdiga produkter och fill rate "
    "mellan den senaste reference och disruption_test.",

    "Vilket produktionsstopp finns konfigurerat i den "
    "senaste körningen med scenario_id disruption_test? "
    "Ange produktionslinje och stoppets varaktighet i minuter.",

    "Hur många färdiga produkter uppnås med sex timmars "
    "full lördagsövertid i senaste disruption_test?",

    "Optimera senaste disruption_test för LINE_02 med "
    "produktionsmål 1800, maximalt 8 timmars lördagsövertid "
    "och minst 95 % fill rate. Ange bästa strategi."
]

for index, question in enumerate(questions, start=1):

    st.markdown(f"**Fråga {index}**")

    st.code(question, language=None, wrap_lines=True)


st.markdown("""
Under **Analysis trace** kan du undersöka vilka
analysverktyg assistenten har använt och vilka data
som hämtats från systemet.

AI-genererade svar kan innehålla fel och bör kontrolleras
mot de underliggande analysresultaten.
""")

st.info(
    "Den offentliga demon tillåter fem AI-analyser "
    "per användarsession och timme."
)

st.divider()


# YTTERLIGARE FUNKTIONER

st.header("Utforska fler funktioner")

st.markdown("""
När du genomfört de fem stegen kan du även undersöka:

- **Production Analytics:** analysera enskilda
  produktionslinjer och produktionsdagar.
- **Scenario Simulator:** testa andra produktionsstopp,
  förändrade cykeltider och övertidslösningar.
- **Predictive Analytics:** undersök hur
  maskininlärningsmodeller kan förutse produktionsresultat.
- **AI Evaluation:** se hur AI-assistenten har testats
  och utvärderats.
- **System Information:** läs mer om systemarkitekturen,
  beräkningsmetoderna och projektets avgränsningar.
""")


st.success(
    "Du har nu genomfört en hel analysprocess, från "
    "förståelse av fabrikens nuläge till identifiering "
    "av problem och utvärdering av möjliga lösningar."
)


st.caption(
    "All fabriksdata är syntetisk. "
    "Förväntade resultat bygger på de angivna "
    "simuleringsförutsättningarna och utgör inte "
    "verifierade resultat från en verklig fabrik."
)
