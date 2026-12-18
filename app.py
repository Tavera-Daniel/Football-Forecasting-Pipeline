import streamlit as st
from FootballData_Fetcher import FootballData_Fetcher

st.title("Premier League Calculator")

@st.cache_data
def load_table():
    return FootballData_Fetcher().FetchLeagueData("PL")

table = load_table()
st.dataframe(table)