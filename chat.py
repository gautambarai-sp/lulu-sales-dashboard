diff --git a/lulu-sales-dashboadexe.py b/lulu-sales-dashboadexe.py
new file mode 100644
index 0000000000000000000000000000000000000000..446ff61182f517f550881ec31680dde63c951dcc
--- /dev/null
+++ b/lulu-sales-dashboadexe.py
@@ -0,0 +1,774 @@
+"""Streamlit dashboard for Lulu sales insights."""
+from __future__ import annotations
+
+from dataclasses import dataclass
+from typing import Dict, Iterable, List, Optional, Tuple
+
+import numpy as np
+import pandas as pd
+import plotly.express as px
+import streamlit as st
+
+
+st.set_page_config(
+    page_title="Lulu Sales Decision Cockpit",
+    layout="wide",
+    page_icon="📊",
+)
+
+st.title("Lulu Sales Decision Cockpit")
+st.caption(
+    "Upload the latest sales and campaign exports to explore city, department, "
+    "campaign, store format, and people insights that support confident "
+    "business decisions."
+)
+
+
+@dataclass
+class DataContext:
+    sales: pd.DataFrame
+    campaign: Optional[pd.DataFrame]
+    primary_metric: str
+    quantity_col: Optional[str]
+    revenue_col: Optional[str]
+    customer_status_col: Optional[str]
+
+
+PRIMARY_COLUMNS: Tuple[Tuple[str, str], ...] = (
+    ("City", "city"),
+    ("Store format", "store_format"),
+    ("Department", "department"),
+    ("Category", "category"),
+    ("Brand", "brand"),
+    ("City zone", "city_zone"),
+    ("Ad channel", "ad_channel"),
+    ("Campaign", "campaign"),
+    ("Nationality", "nationality"),
+    ("Age group", "age_group"),
+    ("Gender", "gender"),
+    ("Sales amount / Revenue", "sales_value"),
+    ("Quantity sold", "quantity"),
+    ("Customer status (New/Loyal)", "customer_status"),
+)
+
+CAMPAIGN_COLUMNS: Tuple[Tuple[str, str], ...] = (
+    ("Campaign", "campaign"),
+    ("Ad channel", "ad_channel"),
+    ("New users", "new_users"),
+    ("Loyal users", "loyal_users"),
+    ("Season / Period", "period"),
+)
+
+SKIP_LABEL = "<skip>"
+
+
+def read_csv(uploaded_file: st.runtime.uploaded_file_manager.UploadedFile) -> pd.DataFrame:
+    df = pd.read_csv(uploaded_file)
+    df.columns = df.columns.str.strip()
+    return df
+
+
+def column_selector(
+    title: str, columns: Iterable[str], mapping_def: Tuple[Tuple[str, str], ...]
+) -> Dict[str, Optional[str]]:
+    st.subheader(title)
+    mapping: Dict[str, Optional[str]] = {}
+    options = [SKIP_LABEL, *list(columns)]
+    for label, slug in mapping_def:
+        default_index = 0
+        normalized = slug.replace("_", " ").lower()
+        for i, option in enumerate(options[1:], start=1):
+            if normalized in option.replace("_", " ").lower():
+                default_index = i
+                break
+        selected = st.selectbox(
+            label,
+            options,
+            index=default_index,
+            key=f"{title}-{slug}",
+            help=(
+                "Choose the column that represents this attribute. "
+                "Select '<skip>' if it is not available in your data."
+            ),
+        )
+        mapping[slug] = None if selected == SKIP_LABEL else selected
+    return mapping
+
+
+def normalise_dataframe(df: pd.DataFrame, mapping: Dict[str, Optional[str]]) -> pd.DataFrame:
+    renamed: Dict[str, str] = {}
+    for slug, source in mapping.items():
+        if source:
+            renamed[source] = slug
+    normalised = df.rename(columns=renamed)
+    numeric_candidates = [
+        "sales_value",
+        "quantity",
+        "revenue",
+        "new_users",
+        "loyal_users",
+    ]
+    for column in numeric_candidates:
+        if column in normalised.columns:
+            normalised[column] = pd.to_numeric(normalised[column], errors="coerce")
+    return normalised
+
+
+def pick_primary_metric(df: pd.DataFrame) -> Tuple[str, Optional[str], Optional[str]]:
+    numeric_candidates = [
+        col
+        for col in ["sales_value", "revenue", "quantity"]
+        if col in df.columns and pd.api.types.is_numeric_dtype(df[col])
+    ]
+    if not numeric_candidates:
+        st.error(
+            "No numeric performance column was mapped. Map either sales, revenue or "
+            "quantity to continue."
+        )
+        st.stop()
+    primary_metric = st.selectbox(
+        "Choose the primary metric used to rank performance",
+        numeric_candidates,
+        format_func=lambda col: {
+            "sales_value": "Sales value",
+            "revenue": "Revenue",
+            "quantity": "Quantity sold",
+        }.get(col, col),
+    )
+    quantity_col = "quantity" if "quantity" in df.columns else None
+    revenue_col = None
+    if primary_metric in {"sales_value", "revenue"}:
+        revenue_col = primary_metric
+    elif "sales_value" in df.columns:
+        revenue_col = "sales_value"
+    elif "revenue" in df.columns:
+        revenue_col = "revenue"
+    return primary_metric, quantity_col, revenue_col
+
+
+def build_context() -> Optional[DataContext]:
+    st.sidebar.header("Data upload")
+    sales_file = st.sidebar.file_uploader(
+        "Sales performance CSV", type=["csv"], key="sales_csv"
+    )
+    campaign_file = st.sidebar.file_uploader(
+        "Campaign performance CSV", type=["csv"], key="campaign_csv"
+    )
+
+    if not sales_file or not campaign_file:
+        st.info("Upload both sales and campaign CSV files to start exploring insights.")
+        return None
+
+    sales_df = read_csv(sales_file)
+    campaign_df = read_csv(campaign_file)
+
+    with st.expander("Configure column mapping", expanded=True):
+        sales_mapping = column_selector(
+            "Sales data mapping", sales_df.columns, PRIMARY_COLUMNS
+        )
+        campaign_mapping = column_selector(
+            "Campaign data mapping", campaign_df.columns, CAMPAIGN_COLUMNS
+        )
+
+    sales_df = normalise_dataframe(sales_df, sales_mapping)
+    campaign_df = normalise_dataframe(campaign_df, campaign_mapping)
+
+    primary_metric, quantity_col, revenue_col = pick_primary_metric(sales_df)
+
+    customer_status_col = "customer_status" if "customer_status" in sales_df.columns else None
+
+    return DataContext(
+        sales=sales_df,
+        campaign=campaign_df,
+        primary_metric=primary_metric,
+        quantity_col=quantity_col,
+        revenue_col=revenue_col,
+        customer_status_col=customer_status_col,
+    )
+
+
+@st.cache_data(show_spinner=False)
+def aggregate_sum(df: pd.DataFrame, by: List[str], metric: str) -> pd.DataFrame:
+    group_cols = [col for col in by if col in df.columns]
+    if not group_cols or metric not in df.columns:
+        return pd.DataFrame(columns=[*group_cols, metric])
+    grouped = df.groupby(group_cols, dropna=False)[metric].sum().reset_index()
+    grouped = grouped.sort_values(metric, ascending=False)
+    return grouped
+
+
+def top_bottom_labels(
+    df: pd.DataFrame, dimension: str, metric: str
+) -> Tuple[Optional[Tuple[str, float]], Optional[Tuple[str, float]]]:
+    if dimension not in df.columns or metric not in df.columns:
+        return None, None
+    totals = (
+        df.groupby(dimension, dropna=False)[metric]
+        .sum()
+        .sort_values(ascending=False)
+    )
+    if totals.empty:
+        return None, None
+    top_name = totals.index[0]
+    top_value = totals.iloc[0]
+    bottom_name = totals.index[-1]
+    bottom_value = totals.iloc[-1]
+    return (str(top_name), float(top_value)), (str(bottom_name), float(bottom_value))
+
+
+def render_metric_pair(
+    title: str,
+    top_info: Optional[Tuple[str, float]],
+    bottom_info: Optional[Tuple[str, float]],
+    metric: str,
+):
+    st.markdown(f"**{title}**")
+    col_top, col_bottom = st.columns(2)
+    if top_info:
+        col_top.metric("Top", top_info[0], help=f"{metric}: {top_info[1]:,.0f}")
+    else:
+        col_top.caption("Not available")
+    if bottom_info:
+        col_bottom.metric("Needs attention", bottom_info[0], help=f"{metric}: {bottom_info[1]:,.0f}")
+    else:
+        col_bottom.caption("Not available")
+
+
+def render_city_tab(ctx: DataContext) -> None:
+    df = ctx.sales
+    if "city" not in df.columns:
+        st.warning("City column was not mapped. Select it in the configuration to see insights.")
+        return
+    metric = ctx.primary_metric
+
+    city_options = sorted(df["city"].dropna().unique())
+    selected_cities = st.multiselect(
+        "Choose cities to analyse", city_options, default=city_options[:1]
+    )
+    if not selected_cities:
+        st.info("Select at least one city to display insights.")
+        return
+
+    for city in selected_cities:
+        st.markdown("---")
+        st.subheader(f"City overview · {city}")
+        city_df = df[df["city"] == city]
+        summary_dimensions = [
+            ("department", "Department"),
+            ("category", "Category"),
+            ("brand", "Brand"),
+            ("city_zone", "City zone"),
+            ("store_format", "Store format"),
+            ("ad_channel", "Ad channel"),
+            ("campaign", "Campaign"),
+            ("nationality", "Nationality"),
+            ("age_group", "Age group"),
+        ]
+        for dimension, label in summary_dimensions:
+            top_info, bottom_info = top_bottom_labels(city_df, dimension, metric)
+            render_metric_pair(
+                f"{label} performance", top_info, bottom_info, metric.title()
+            )
+
+        st.markdown("#### Performance distribution")
+        available_dimensions = [
+            dimension
+            for dimension, _ in summary_dimensions
+            if dimension in city_df.columns
+        ]
+        selected_dimension = st.selectbox(
+            f"Distribution attribute for {city}",
+            options=available_dimensions,
+            index=0,
+            key=f"city-dist-{city}",
+            format_func=lambda col: col.replace("_", " ").title(),
+        )
+        grouped = aggregate_sum(city_df, [selected_dimension], metric)
+        if not grouped.empty:
+            fig = px.bar(
+                grouped,
+                x=selected_dimension,
+                y=metric,
+                color=selected_dimension,
+                title=f"{metric.replace('_', ' ').title()} by {selected_dimension.replace('_', ' ').title()} in {city}",
+                labels={metric: metric.replace("_", " ").title()},
+            )
+            fig.update_layout(showlegend=False)
+            st.plotly_chart(fig, use_container_width=True)
+        else:
+            st.caption("Not enough data to plot distribution.")
+
+        st.markdown("#### Insights & recommendations")
+        recommendations: List[str] = []
+        top_age, bottom_age = top_bottom_labels(city_df, "age_group", metric)
+        top_zone, bottom_zone = top_bottom_labels(city_df, "city_zone", metric)
+        top_department, bottom_department = top_bottom_labels(city_df, "department", metric)
+        top_campaign, bottom_campaign = top_bottom_labels(city_df, "campaign", metric)
+
+        if top_age:
+            recommendations.append(
+                f"**Core buyers:** {top_age[0]} contributes the highest {metric.replace('_', ' ')}."
+            )
+        if bottom_age:
+            recommendations.append(
+                f"**Growth opportunity:** focus on {bottom_age[0]} to lift engagement through dedicated messaging."
+            )
+        if top_zone and bottom_zone:
+            recommendations.append(
+                f"**Zone strategy:** replicate initiatives from {top_zone[0]} into {bottom_zone[0]}."
+            )
+        if top_department and bottom_department:
+            recommendations.append(
+                f"**Merchandising:** expand {top_department[0]} availability while rethinking the assortment of {bottom_department[0]}."
+            )
+        if top_campaign:
+            recommendations.append(
+                f"**Winning playbook:** campaign '{top_campaign[0]}' is the benchmark performer."
+            )
+        if bottom_campaign:
+            recommendations.append(
+                f"**Campaign to fix:** campaign '{bottom_campaign[0]}' needs a refreshed offer or channel mix."
+            )
+
+        if recommendations:
+            st.markdown("\n".join(f"- {rec}" for rec in recommendations))
+
+        if top_campaign and bottom_department and bottom_zone and top_age:
+            top_val = top_campaign[1]
+            bottom_val = bottom_department[1] if bottom_department[1] else 0
+            if bottom_val > 0:
+                uplift_pct = max((top_val - bottom_val) / bottom_val * 100, 0)
+            else:
+                uplift_pct = top_val * 100
+            st.markdown(
+                (
+                    f"**Campaign brief:** scale '{top_campaign[0]}' into the {bottom_department[0]} "
+                    f"assortment for {top_age[0]} shoppers in {bottom_zone[0]}. Expected uplift: "
+                    f"~{uplift_pct:,.1f}% if performance matches city best-in-class."
+                )
+            )
+
+        st.markdown("#### Cross-city benchmark")
+        if top_department:
+            peer_df = df[df["department"] == top_department[0]]
+            peer_grouped = aggregate_sum(peer_df, ["city"], metric)
+            if not peer_grouped.empty:
+                st.dataframe(
+                    peer_grouped.rename(columns={
+                        "city": "City",
+                        metric: metric.replace("_", " ").title(),
+                    }),
+                    use_container_width=True,
+                )
+
+        st.markdown("#### Questions for the city team")
+        st.text_area(
+            f"Document open questions for {city}",
+            placeholder="List the decisions, approvals or data points needed to act on these recommendations.",
+            key=f"city-questions-{city}",
+        )
+
+
+def department_profitability(df: pd.DataFrame, metric: str, quantity_col: Optional[str]) -> pd.DataFrame:
+    group_cols = [col for col in ["department", "city", "store_format"] if col in df.columns]
+    if metric not in df.columns:
+        return pd.DataFrame()
+    grouped = df.groupby(group_cols, dropna=False)[metric].sum().reset_index()
+    if quantity_col and quantity_col in df.columns:
+        qty = (
+            df.groupby(group_cols, dropna=False)[quantity_col]
+            .sum()
+            .reset_index()[quantity_col]
+        )
+        grouped["quantity"] = qty
+    return grouped
+
+
+def render_department_tab(ctx: DataContext) -> None:
+    df = ctx.sales
+    metric = ctx.primary_metric
+    high_potential_department: Optional[str] = None
+
+    if "department" not in df.columns:
+        st.warning("Department column is required for this view.")
+        return
+
+    st.markdown("### Department overview")
+    dimensions = [col for col in ["city", "store_format", "ad_channel", "age_group"] if col in df.columns]
+
+    for dimension in dimensions:
+        st.markdown(f"#### {dimension.replace('_', ' ').title()} comparison")
+        grouped = aggregate_sum(df, ["department", dimension], metric)
+        if grouped.empty:
+            st.caption("Not enough data to compare.")
+            continue
+        top_rows = grouped.groupby("department").head(1)
+        st.dataframe(top_rows, use_container_width=True)
+
+    if ctx.quantity_col and ctx.revenue_col:
+        st.markdown("#### High revenue, low quantity departments")
+        if ctx.quantity_col in df.columns and ctx.revenue_col in df.columns:
+            grouped = df.groupby("department", dropna=False).agg(
+                {
+                    ctx.revenue_col: "sum",
+                    ctx.quantity_col: "sum",
+                }
+            )
+            grouped = grouped[grouped[ctx.quantity_col] > 0]
+            grouped["revenue_per_unit"] = (
+                grouped[ctx.revenue_col] / grouped[ctx.quantity_col]
+            )
+            grouped = grouped.sort_values(
+                ["revenue_per_unit", ctx.quantity_col], ascending=[False, True]
+            )
+            if not grouped.empty:
+                styled = grouped.reset_index()
+                labels = []
+                length = len(styled)
+                for idx in range(length):
+                    if idx == 0:
+                        labels.append("Lead focus")
+                    elif idx == length - 1:
+                        labels.append("Tail focus")
+                    elif idx == length // 2:
+                        labels.append("Middle focus")
+                    else:
+                        labels.append("Monitor")
+                styled["Focus tier"] = labels
+                st.dataframe(styled, use_container_width=True)
+                high_potential = styled.iloc[0]
+                high_potential_department = str(high_potential['department'])
+                st.caption(
+                    f"{high_potential_department} shows premium revenue/unit but needs volume acceleration."
+                )
+
+    st.markdown("#### Campaign effectiveness by department")
+    if "campaign" in df.columns:
+        campaign_perf = aggregate_sum(df, ["campaign", "department"], metric)
+        if not campaign_perf.empty:
+            best_campaign = (
+                campaign_perf.groupby("campaign")[metric].sum().sort_values(ascending=False).head(1)
+            )
+            worst_campaign = (
+                campaign_perf.groupby("campaign")[metric].sum().sort_values(ascending=True).head(1)
+            )
+            st.dataframe(campaign_perf, use_container_width=True)
+            summary_best = (
+                campaign_perf.sort_values(metric, ascending=False)
+                .groupby("campaign")
+                .head(1)
+                .set_index("campaign")
+                .rename(
+                    columns={
+                        "department": "Best department",
+                        metric: f"Best {metric}",
+                    }
+                )
+            )
+            summary_worst = (
+                campaign_perf.sort_values(metric, ascending=True)
+                .groupby("campaign")
+                .head(1)
+                .set_index("campaign")
+                .rename(
+                    columns={
+                        "department": "Underperforming department",
+                        metric: f"Lowest {metric}",
+                    }
+                )
+            )
+            campaign_summary = summary_best.join(summary_worst, how="outer")
+            st.dataframe(campaign_summary, use_container_width=True)
+            if not best_campaign.empty and not worst_campaign.empty:
+                st.markdown(
+                    (
+                        f"- **Recommended campaign:** {best_campaign.index[0]} works across departments.\n"
+                        f"- **Retire campaign:** {worst_campaign.index[0]} is underperforming."
+                    )
+                )
+            dept_counts = campaign_perf.groupby("campaign")["department"].nunique()
+            successful_campaigns = dept_counts[dept_counts >= 3]
+            if not successful_campaigns.empty and high_potential_department:
+                candidate_scores = (
+                    campaign_perf[campaign_perf["campaign"].isin(successful_campaigns.index)]
+                    .groupby("campaign")[metric]
+                    .sum()
+                    .sort_values(ascending=False)
+                )
+                if not candidate_scores.empty:
+                    champion_campaign = candidate_scores.index[0]
+                    campaign_avg = (
+                        campaign_perf[campaign_perf["campaign"] == champion_campaign][metric].mean()
+                    )
+                    dept_current = df[df["department"] == high_potential_department][metric].sum()
+                    if dept_current > 0:
+                        uplift = max((campaign_avg - dept_current) / dept_current * 100, 0)
+                    else:
+                        uplift = campaign_avg * 100
+                    st.info(
+                        f"Push {high_potential_department} with campaign '{champion_campaign}' for an estimated uplift of ~{uplift:,.1f}% based on campaign averages."
+                    )
+
+    st.markdown("#### Recommendations")
+    recs: List[str] = []
+    top_dep, bottom_dep = top_bottom_labels(df, "department", metric)
+    if top_dep:
+        recs.append(
+            f"Scale {top_dep[0]} assortment in high traffic store formats to keep momentum."
+        )
+    if bottom_dep:
+        recs.append(
+            f"Assign a revitalisation squad to {bottom_dep[0]} with targeted campaigns and cross-selling."
+        )
+    if ctx.quantity_col and ctx.quantity_col in df.columns:
+        low_qty = (
+            df.groupby("department")[ctx.quantity_col]
+            .sum()
+            .sort_values(ascending=True)
+            .head(3)
+        )
+        for dep, qty in low_qty.items():
+            recs.append(
+                f"Increase visibility for {dep} (only {qty:,.0f} units) through bundled offers."
+            )
+    if recs:
+        st.markdown("\n".join(f"- {rec}" for rec in recs))
+
+    st.markdown("#### Questions for the merchandising team")
+    st.text_area(
+        "Capture follow-ups",
+        placeholder="What actions or tests are needed to unlock growth by department?",
+        key="dept-questions",
+    )
+
+
+def render_campaign_tab(ctx: DataContext) -> None:
+    df = ctx.sales
+    metric = ctx.primary_metric
+    st.markdown("### Campaign and channel performance")
+    if "campaign" not in df.columns:
+        st.warning("Campaign column not available in sales data.")
+        return
+
+    pivot_dimensions = [
+        ("department", "Department"),
+        ("city", "City"),
+        ("age_group", "Age group"),
+    ]
+    for column, label in pivot_dimensions:
+        if column not in df.columns:
+            continue
+        grouped = aggregate_sum(df, ["campaign", column], metric)
+        if grouped.empty:
+            continue
+        st.markdown(f"#### {label} view")
+        st.dataframe(grouped, use_container_width=True)
+
+    if ctx.campaign is not None and not ctx.campaign.empty:
+        st.markdown("#### User acquisition vs loyalty")
+        campaign_df = ctx.campaign
+        if {"campaign", "new_users", "loyal_users"}.issubset(campaign_df.columns):
+            melted = campaign_df.melt(
+                id_vars=[col for col in ["campaign", "ad_channel", "period"] if col in campaign_df.columns],
+                value_vars=["new_users", "loyal_users"],
+                var_name="user_type",
+                value_name="count",
+            )
+            fig = px.bar(
+                melted,
+                x="campaign",
+                y="count",
+                color="user_type",
+                barmode="group",
+                facet_col="ad_channel" if "ad_channel" in melted.columns else None,
+                title="New vs loyal users by campaign",
+            )
+            st.plotly_chart(fig, use_container_width=True)
+
+    seasonal_keywords = ["ramadan", "back to school", "eid", "christmas"]
+    seasonal_rows: List[str] = []
+    if "campaign" in df.columns:
+        for campaign_name in df["campaign"].dropna().unique():
+            lower_name = str(campaign_name).lower()
+            if any(keyword in lower_name for keyword in seasonal_keywords):
+                seasonal_rows.append(campaign_name)
+    if seasonal_rows:
+        st.markdown("#### Seasonal campaign opportunities")
+        st.write(
+            "Leverage high engagement windows by preparing creatives, inventory and delivery "
+            "capacity for the following campaigns:"
+        )
+        for name in seasonal_rows:
+            st.markdown(f"- {name}")
+    else:
+        st.caption("No seasonal campaigns detected in the mapped data.")
+
+    st.markdown("#### Recommendations")
+    recommendations = [
+        "Bundle free delivery vouchers to web newcomers to accelerate trial.",
+        "Extend loyalty perks to repeating users in the top performing campaigns.",
+        "Turn off channels that do not deliver incremental sales after two optimisation cycles.",
+    ]
+    st.markdown("\n".join(f"- {rec}" for rec in recommendations))
+
+    st.markdown("#### Campaign team questionnaire")
+    st.text_area(
+        "List open questions",
+        placeholder="Which campaigns require new creatives? What incentives are needed?",
+        key="campaign-questions",
+    )
+
+
+def render_store_format_tab(ctx: DataContext) -> None:
+    df = ctx.sales
+    metric = ctx.primary_metric
+    if "store_format" not in df.columns:
+        st.warning("Store format column not available.")
+        return
+
+    st.markdown("### Store format performance")
+    grouped = aggregate_sum(df, ["store_format", "city"], metric)
+    if not grouped.empty:
+        st.dataframe(grouped, use_container_width=True)
+
+    st.markdown("#### Department mix by format")
+    if "department" in df.columns:
+        format_department = aggregate_sum(df, ["store_format", "department"], metric)
+        if not format_department.empty:
+            fig = px.treemap(
+                format_department,
+                path=["store_format", "department"],
+                values=metric,
+                title="Contribution of departments by store format",
+            )
+            st.plotly_chart(fig, use_container_width=True)
+
+    st.markdown("#### Customer personas")
+    persona_dimensions = [
+        ("age_group", "Age group"),
+        ("nationality", "Nationality"),
+        ("gender", "Gender"),
+    ]
+    for column, label in persona_dimensions:
+        if column not in df.columns:
+            continue
+        persona = aggregate_sum(df, ["store_format", column], metric)
+        if persona.empty:
+            continue
+        st.markdown(f"**{label}**")
+        st.dataframe(persona, use_container_width=True)
+
+    if "campaign" in df.columns:
+        st.markdown("#### Campaigns by format")
+        campaign_format = aggregate_sum(df, ["store_format", "campaign"], metric)
+        if not campaign_format.empty:
+            st.dataframe(campaign_format, use_container_width=True)
+
+    st.markdown("#### Recommendations")
+    st.markdown(
+        "- Double down on high-performing formats with best-in-class campaigns.\n"
+        "- Pair underperforming formats with proven campaigns from peer cities.\n"
+        "- Introduce value-added services (express delivery, click & collect) in formats with latent demand."
+    )
+
+    st.markdown("#### Store format questionnaire")
+    st.text_area(
+        "Questions for the operations team",
+        placeholder="What investments or experiments are needed per format?",
+        key="format-questions",
+    )
+
+
+def render_people_tab(ctx: DataContext) -> None:
+    df = ctx.sales
+    metric = ctx.primary_metric
+    st.markdown("### People insights")
+
+    persona_dimensions = [
+        ("nationality", "Nationality"),
+        ("age_group", "Age group"),
+        ("gender", "Gender"),
+    ]
+    available_persona = [dim for dim, _ in persona_dimensions if dim in df.columns]
+    if not available_persona:
+        st.warning("Person-level columns were not mapped.")
+        return
+
+    for dimension, label in persona_dimensions:
+        if dimension not in df.columns:
+            continue
+        st.markdown(f"#### {label} overview")
+        persona = aggregate_sum(df, [dimension, "department", "store_format"], metric)
+        if persona.empty:
+            st.caption("Not enough data to describe this persona.")
+            continue
+        st.dataframe(persona, use_container_width=True)
+        top_entry = persona.iloc[0]
+        st.markdown(
+            f"- **Top combination:** {label} {top_entry[dimension]} drives {top_entry['department']} in {top_entry['store_format']}."
+        )
+        bottom_entry = persona.iloc[-1]
+        st.markdown(
+            f"- **Untapped opportunity:** {label} {bottom_entry[dimension]} under-indexes for {bottom_entry['department']} in {bottom_entry['store_format']}."
+        )
+
+    st.markdown("#### Loyalty signals")
+    if ctx.customer_status_col and ctx.customer_status_col in df.columns:
+        loyalty = aggregate_sum(df, [ctx.customer_status_col], metric)
+        if not loyalty.empty:
+            st.dataframe(loyalty, use_container_width=True)
+    else:
+        st.caption("Customer status column not provided; unable to split loyal vs new users.")
+
+    st.markdown("#### Recommendations & insights")
+    st.markdown(
+        "- Nurture the most loyal persona segment with exclusive bundles.\n"
+        "- Deploy targeted ads to the underpenetrated persona identified above.\n"
+        "- Tailor store merchandising by persona preferences (e.g. groceries near entrance for families)."
+    )
+
+    st.markdown("#### People insights questionnaire")
+    st.text_area(
+        "Clarify next steps",
+        placeholder="What further qualitative research is needed?",
+        key="people-questions",
+    )
+
+
+def render_dashboard(ctx: DataContext) -> None:
+    st.sidebar.success("Files processed successfully.")
+    st.sidebar.markdown(
+        f"**Primary metric:** {ctx.primary_metric.replace('_', ' ').title()}"
+    )
+    st.sidebar.markdown("Use the tabs to explore each decision area.")
+
+    st.markdown("### Data preview")
+    st.dataframe(ctx.sales.head(), use_container_width=True)
+
+    tabs = st.tabs(
+        [
+            "City",
+            "Department",
+            "Campaigns & Channels",
+            "Store format",
+            "People",
+        ]
+    )
+
+    with tabs[0]:
+        render_city_tab(ctx)
+    with tabs[1]:
+        render_department_tab(ctx)
+    with tabs[2]:
+        render_campaign_tab(ctx)
+    with tabs[3]:
+        render_store_format_tab(ctx)
+    with tabs[4]:
+        render_people_tab(ctx)
+
+
+ctx = build_context()
+if ctx:
+    render_dashboard(ctx)
+else:
+    st.stop()
