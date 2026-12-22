import streamlit as st

from src.ui.page_help import PAGE_HELP


st.set_page_config(
    page_title="AI Digital Twin",
    page_icon=":material/factory:",
    layout="wide",
    initial_sidebar_state="expanded"
)

pages = {

    "Overview": [

    st.Page(
        "src/ui/home.py",
        title="Home",
        icon=":material/home:",
        default=True
    ),

    st.Page(
        "src/ui/executive.py",
        title="Executive Dashboard",
        icon=":material/dashboard:"
    )
],

    "Factory": [

        st.Page(
            "src/ui/factory_builder.py",
            title="Factory Builder",
            icon=":material/build:"
        ),

        st.Page(
            "src/ui/factory_overview.py",
            title="Factory Overview",
            icon=":material/account_tree:"
        ),

        st.Page(
            "src/ui/factory_results.py",
            title="Factory Results",
            icon=":material/assessment:"
        )
    ],

        "Analytics": [

        st.Page(
            "src/ui/production.py",
            title="Production Analytics",
            icon=":material/monitoring:"
        ),

        st.Page(
            "src/ui/factory_history.py",
            title="Factory History",
            icon=":material/history:"
        )
    ],

    "Decision Support": [

        st.Page(
            "src/ui/scenario_simulator.py",
            title="Scenario Simulator",
            icon=":material/science:"
        ),

        st.Page(
            "src/ui/root_cause_analysis.py",
            title="Root Cause Analysis",
            icon=":material/search:"
        ),

        st.Page(
            "src/ui/factory_optimization.py",
            title="Optimization",
            icon=":material/tune:"
        )
    ],

    "Artificial Intelligence": [

        st.Page(
            "src/ui/factory_agent.py",
            title="AI Business Agent",
            icon=":material/smart_toy:"
        ),

        st.Page(
            "src/ui/predictive_analytics.py",
            title="Predictive Analytics",
            icon=":material/query_stats:"
        ),

        st.Page(
            "src/ui/agent_evaluation.py",
            title="AI Evaluation",
            icon=":material/fact_check:"
        )
    ],

    "Documentation": [

        st.Page(
            "src/ui/system_information.py",
            title="System Information",
            icon=":material/account_tree:"
        ),

        st.Page(
            "src/ui/user_guide.py",
            title="User Guide",
            icon=":material/menu_book:"
        )
    ]
}

navigation = st.navigation(
    pages,
    position="hidden"
)

with st.sidebar:

    st.markdown("### AI Digital Twin")

    st.caption("Intelligent Supply Chain System")

    for section, section_pages in pages.items():

        st.caption(section)

        for page in section_pages:

            st.page_link(page, width="stretch")

page_information = PAGE_HELP.get(navigation.title)

if page_information:

    with st.expander(
        "About this page",
        expanded=False
    ):

        st.write(page_information["purpose"])

        st.write(page_information["action"])


navigation.run()