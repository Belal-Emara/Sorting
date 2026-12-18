"""Entry point:  streamlit run main.py"""

import streamlit as st

st.set_page_config(page_title="Sorting Algorithms", page_icon=":material/sort:", layout="wide")

from components.styles import inject_css  # noqa: E402  (after set_page_config)
from pages import algorithm_details, benchmark_results, home  # noqa: E402

inject_css()

navigation = st.navigation(
    [
        st.Page(home.render, title="Dashboard", icon=":material/dashboard:", url_path="dashboard", default=True),
        st.Page(benchmark_results.render, title="Benchmark Results", icon=":material/bar_chart:", url_path="results"),
        st.Page(algorithm_details.render, title="Algorithm Details", icon=":material/info:", url_path="algorithms"),
    ]
)

with st.sidebar:
    st.caption("Sorting algorithm comparison")

navigation.run()
