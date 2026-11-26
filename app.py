# MIS412 - Yusuf Allam  - Interactive Streamlit Data Dashboard

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='Global Health Dashboard', layout='wide')
st.title('Global Health Data Dashboard')

# Link to the CSV on my GitHub so that the app can load it from the web
DATA_URL = 'https://raw.githubusercontent.com/yallamccsu/health-dashboard/main/global_health_data.csv'

# loads the CSV cached so that it doesn't reload every time
@st.cache_data
def load_data():
  """Load the global health data from the web and return a dataframe."""
  return pd.read_csv(DATA_URL)

# Cleans the data and makes the new columns
@st.cache_data
def clean_data(df):
  """ Fix the dates, drop duplicates and missing rows, and add the 
  new cases, new deaths, and fatality (%) columns."""
  df['Date'] = pd.to_datetime(df['Date'])
  df = df.drop_duplicates()
  df = df.dropna()
  df = df.sort_values(['Country', 'Date'])

# data is cumulative so new per day = today minus yesterday
  df['New Cases'] = df.groupby('Country')['Confirmed'].diff().fillna(0)
  df['New Deaths'] = df.groupby('Country')['Deaths'].diff().fillna(0)

# fatality rate
  df['Fatality Rate (%)'] = df['Deaths'] / df['Confirmed'] * 100
  return df

def plot_trends(filtered, metric):
  """Make the line chart of the metric over time for each country."""
  fig = px.line(
  filtered,
  x='Date',
  y=metric,
  color='Country',
  title=f'{metric} over time',
)
  return fig

def plot_comparison(df, countries):
  """Make the bar chart of average new cases over the last 7 days."""
  last_week = df[df['Date'] > df['Date'].max() - pd.Timedelta(days=7)]
  last_week = last_week[last_week['Country'].isin(countries)]
  avg = last_week.groupby('Country')['New Cases'].mean().reset_index()
  fig = px.bar(
    avg, 
    x='Country',
    y='New Cases',
    color='Country',
    title='Average daily new cases (last seven days)',
)
  return fig

# load and clean the data, show an error if something goes wrong
try:
  df = clean_data(load_data())
except Exception:
  st.error('Could not load the data')
  st.stop()

#sidebar controls
st.sidebar.header('Dashboard Controls')
countries = st.sidebar.multiselect(
  'Select countries (max 5)',
  options=sorted(df['Country'].unique()),
  default=['Brazil', 'Germany'],
  max_selections=5
)

metric = st.sidebar.radio(
'Select a metric',
[ 'Confirmed', 'Deaths', 'Fatality Rate (%)']
)

# need at least one country, or there's nothing to show
if len(countries) == 0:
  st.warning('please select at least one country.')
  st.stop()

# date slider
start_date = df['Date'].min().date()
end_date = df['Date'].max().date()
date_range = st.slider(
  'Select date range',
  min_value=start_date,
  max_value=end_date,
  value=(start_date, end_date),
)

# Filter by country and dates
filtered = df[df['Country'].isin(countries)]
filtered = filtered[
  (filtered['Date'].dt.date >= date_range[0])
  & (filtered['Date'].dt.date <= date_range[1])
]

if filtered.empty:
 st.warning('no data for the date range.')
 st.stop()

# line chart
st.subheader('Trend over time')

st.plotly_chart(plot_trends(filtered,metric))

# 2 columns, table left and bar chart right
col1, col2 = st.columns(2)

with col1:
  st.subheader('summary table')
  # latest day only 
  latest = df[df['Date'] == df['Date'].max()]
  latest = latest[latest['Country'].isin(countries)]
  summary = latest[['Country', metric]]
  summary = summary.sort_values(metric, ascending=False)
  st.dataframe(summary, hide_index=True)

with col2:
  st.subheader('Comparative Analysis')
  st.plotly_chart(plot_comparison(df, countries))
