
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio
import base64
import calendar

st.title("🕊️ Bird Observation Dashboard")

# --- Load and Prepare Data ---
df_forest = pd.read_csv("df_forest.csv")
df_grassland = pd.read_csv("df_grassland.csv")

df_grassland.rename(columns={"NPSTaxonCode": "TaxonCode"}, inplace=True)
df_forest["Site_Name"] = "Unknown"
df_grassland["Previously_Obs"] = pd.NA
df_forest["Habitat"] = "Forest"
df_grassland["Habitat"] = "Grassland"
df = pd.concat([df_forest, df_grassland], ignore_index=True)

# Derived columns
df["Month"] = pd.to_datetime(df["Date"], errors='coerce').dt.month
df["Month_Name"] = df["Month"].apply(lambda x: calendar.month_name[int(x)] if pd.notna(x) else None)

if "Season" not in df.columns:
    df["Season"] = df["Month"].map({
        12: "Winter", 1: "Winter", 2: "Winter",
        3: "Spring", 4: "Spring", 5: "Spring",
        6: "Summer", 7: "Summer", 8: "Summer",
        9: "Autumn", 10: "Autumn", 11: "Autumn"
    })

df["Count"] = pd.to_numeric(df["Initial_Three_Min_Cnt"], errors="coerce").fillna(0).astype(float)

# --- Sidebar Filters ---
st.sidebar.header("🔍 Filter Options")
habitats = st.sidebar.multiselect("Select Habitat", df["Habitat"].unique())

all_species = df["Common_Name"].dropna().unique()
select_all_species = st.sidebar.checkbox("Select All Species", value=True)
species = st.sidebar.multiselect("Select Species", all_species, default=list(all_species) if select_all_species else [])

year = st.sidebar.selectbox("Select Year", sorted(df["Year"].dropna().unique()))

# 🔁 Month filter (multiselect + month names)
month_options = df["Month"].dropna().unique()
month_name_map = {m: calendar.month_name[int(m)] for m in month_options}
month_names = [month_name_map[m] for m in sorted(month_name_map)]
selected_months = st.sidebar.multiselect("Select Month(s)", options=month_names, default=month_names)

# Filter logic
filtered_df = df.copy()
if habitats:
    filtered_df = filtered_df[filtered_df["Habitat"].isin(habitats)]
if species:
    filtered_df = filtered_df[filtered_df["Common_Name"].isin(species)]

filtered_df = filtered_df[(filtered_df["Year"] == year) &
                          (filtered_df["Month_Name"].isin(selected_months))]

# --- 1. Top 10 Species ---
st.subheader("🏆 Top 10 Most Observed Bird Species")
top_species = df.groupby("Common_Name")["Count"].sum().nlargest(10).reset_index()
fig1 = px.bar(top_species, x="Count", y="Common_Name", orientation="h",
              title="Top 10 Bird Species by Total Observations",
              color="Count", color_continuous_scale="Tealgrn")
st.plotly_chart(fig1, use_container_width=True)

# --- 2. Habitat-wise Diversity ---
st.subheader("🌿 Habitat-wise Species Diversity")
species_diversity = df.groupby("Habitat")["Common_Name"].nunique().reset_index(name="Species Count")
fig2 = px.pie(species_diversity, names="Habitat", values="Species Count",
              title="Bird Species Diversity by Habitat",
              color_discrete_sequence=px.colors.sequential.RdBu)
st.plotly_chart(fig2, use_container_width=True)

# --- 3. Monthly Trends for Selected Species ---
if species:
    st.subheader("📈 Monthly Observation Trends for Selected Species")
    trend_df = df[df["Common_Name"].isin(species)]
    trend_df["Month_Name"] = trend_df["Month"].apply(lambda x: calendar.month_name[int(x)] if pd.notna(x) else None)
    trend_grouped = trend_df.groupby(["Month_Name", "Common_Name"])["Count"].sum().reset_index()
    trend_grouped["Month_Num"] = trend_grouped["Month_Name"].apply(lambda x: list(calendar.month_name).index(x))
    trend_grouped.sort_values("Month_Num", inplace=True)
    fig3 = px.line(trend_grouped, x="Month_Name", y="Count", color="Common_Name",
                   title="Monthly Trends of Selected Bird Species")
    st.plotly_chart(fig3, use_container_width=True)

# --- 4. High-Activity Regions and Seasons ---
if species:
    st.subheader("📍 High-Activity Regions and Seasons for Selected Species")
    activity_df = df[df["Common_Name"].isin(species)]
    region_season_group = activity_df.groupby(["Plot_Name", "Season", "Common_Name"])["Count"].sum().reset_index()
    fig4 = px.sunburst(region_season_group,
                       path=["Common_Name", "Season", "Plot_Name"],
                       values="Count",
                       title="Activity by Species → Season → Plot",
                       color="Count", color_continuous_scale="Sunset")
    st.plotly_chart(fig4, use_container_width=True)

# --- 5. Environmental Influence ---
st.subheader("🌦️ Influence of Environmental Factors on Bird Activity")
env_cols = ["Temperature", "Humidity", "Sky", "Wind", "Disturbance"]
env_df = df[df["Common_Name"].isin(species)] if species else df
env_df["Count"] = pd.to_numeric(env_df["Count"], errors="coerce").fillna(0).astype(float)

if not env_df[env_cols].dropna().empty:
    fig5 = px.box(env_df, x="Sky", y="Count", color="Sky",
                  title="Bird Activity by Sky Condition")
    st.plotly_chart(fig5, use_container_width=True)

    fig6 = px.scatter(env_df, x="Temperature", y="Humidity", size="Count",
                      color="Common_Name" if species else "Habitat",
                      hover_data=["Common_Name", "Count"],
                      title="Temperature vs Humidity Colored by Species")
    st.plotly_chart(fig6, use_container_width=True)
else:
    st.info("Environmental data not available for analysis.")

# --- 6. At-Risk Species ---
st.subheader("🚨 At-Risk Species and Conservation Priorities")
if "PIF_Watchlist_Status" in df.columns:
    risk_df = df[df["PIF_Watchlist_Status"].notna()]
    at_risk_summary = risk_df.groupby(["Common_Name", "PIF_Watchlist_Status"])["Count"].sum().reset_index()
    top_risks = at_risk_summary.sort_values(by="Count", ascending=False).head(10)
    fig7 = px.bar(top_risks, x="Count", y="Common_Name", color="PIF_Watchlist_Status",
                  orientation="h", title="Top At-Risk Bird Species by Count")
    st.plotly_chart(fig7, use_container_width=True)

# --- Download Section ---
st.subheader("⬇️ Download Report Visualizations")
chart_download_options = {
    "Top 10 Species": fig1,
    "Species Diversity Pie": fig2,
    "Monthly Trends": fig3
}
for chart_title, chart in chart_download_options.items():
    img_bytes = chart.to_image(format="png")
    b64 = base64.b64encode(img_bytes).decode()
    href = f'<a href="data:image/png;base64,{b64}" download="{chart_title}.png">📥 Download {chart_title}</a>'
    st.markdown(href, unsafe_allow_html=True)


