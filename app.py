{\rtf1\ansi\ansicpg1252\cocoartf2761
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\paperw11900\paperh16840\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 import streamlit as st\
import pandas as pd\
import numpy as np\
import random\
import plotly.express as px\
\
# ---------------------------\
# Generate Synthetic Data\
# ---------------------------\
def generate_data(n=100):\
    np.random.seed(42)\
    genders = ["Male", "Female"]\
    age_groups = ["18-25", "26-35", "36-45", "46-60", "60+"]\
    locations = ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah"]\
    categories = ["Groceries", "Electronics", "Clothing", "Household", "Beverages"]\
\
    data = \{\
        "TransactionID": range(1, n + 1),\
        "CustomerID": np.random.randint(1000, 2000, n),\
        "Gender": np.random.choice(genders, n),\
        "AgeGroup": np.random.choice(age_groups, n),\
        "Location": np.random.choice(locations, n),\
        "ProductCategory": np.random.choice(categories, n),\
        "SalesAmount": np.round(np.random.uniform(20, 2000, n), 2),\
    \}\
\
    return pd.DataFrame(data)\
\
df = generate_data(100)\
\
# ---------------------------\
# Streamlit Dashboard\
# ---------------------------\
st.set_page_config(page_title="Lulu UAE Sales Dashboard", layout="wide")\
st.title("\uc0\u55357 \u56522  Lulu Hypermart UAE - Sales Dashboard")\
\
# Sidebar Filters\
st.sidebar.header("Filter Data")\
gender_filter = st.sidebar.multiselect("Select Gender", df["Gender"].unique(), default=df["Gender"].unique())\
age_filter = st.sidebar.multiselect("Select Age Group", df["AgeGroup"].unique(), default=df["AgeGroup"].unique())\
location_filter = st.sidebar.multiselect("Select Location", df["Location"].unique(), default=df["Location"].unique())\
category_filter = st.sidebar.multiselect("Select Product Category", df["ProductCategory"].unique(), default=df["ProductCategory"].unique())\
\
# Apply Filters\
filtered_df = df[\
    (df["Gender"].isin(gender_filter)) &\
    (df["AgeGroup"].isin(age_filter)) &\
    (df["Location"].isin(location_filter)) &\
    (df["ProductCategory"].isin(category_filter))\
]\
\
# KPIs\
total_sales = filtered_df["SalesAmount"].sum()\
avg_sales = filtered_df["SalesAmount"].mean()\
num_transactions = filtered_df.shape[0]\
\
col1, col2, col3 = st.columns(3)\
col1.metric("Total Sales (AED)", f"\{total_sales:,.2f\}")\
col2.metric("Average Sales (AED)", f"\{avg_sales:,.2f\}")\
col3.metric("Number of Transactions", num_transactions)\
\
st.markdown("---")\
\
# Charts\
col4, col5 = st.columns(2)\
\
with col4:\
    fig1 = px.bar(filtered_df.groupby("AgeGroup")["SalesAmount"].sum().reset_index(),\
                  x="AgeGroup", y="SalesAmount", title="Sales by Age Group",\
                  text_auto=True, color="AgeGroup")\
    st.plotly_chart(fig1, use_container_width=True)\
\
with col5:\
    fig2 = px.pie(filtered_df, names="ProductCategory", values="SalesAmount",\
                  title="Sales by Product Category")\
    st.plotly_chart(fig2, use_container_width=True)\
\
fig3 = px.bar(filtered_df.groupby("Location")["SalesAmount"].sum().reset_index(),\
              x="Location", y="SalesAmount", title="Sales by Location",\
              text_auto=True, color="Location")\
st.plotly_chart(fig3, use_container_width=True)\
\
st.markdown("\uc0\u9989  Data shown is **synthetic** and for demonstration only.")\
}