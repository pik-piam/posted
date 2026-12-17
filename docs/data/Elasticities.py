# ---
# jupyter:
#   jupytext:
#     formats: py:percent,ipynb
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.1
#   kernelspec:
#     display_name: Python (docs)
#     language: python
#     name: docs
# ---

# %% [markdown]
# # Elasticities

# %% [markdown]
# This dataset contains own-price elasticities of supply and demand for natural gas and crude oil, as reported in the literature.

# %%
# Dependencies.
from IPython.display import HTML, Markdown

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from posted import TEDF


# Set variable of TEDF.
var = "Elasticities"

# Loading the TEDF.
tedf = TEDF.load(var)

# %% [markdown]
# ## Fields

# %% [markdown]
# The data is distinguished across the following fields. Entries for which a source does not specify a field are marked `N/S` (not specified).

# %%
Markdown(
    "\n\n".join(
        f"### {field.name} (`{col_id}`)\n\n"
        + "\n".join(f"* **{code}**: {desc}" for code, desc in field.codes.items())
        for col_id, field in tedf.fields.items()
        if col_id not in ["source", "region"]
    )
)

# %% [markdown]
# ## Aggregated parameters

# %% [markdown]
# Aggregating the data with the NOSLAG workflow averages over all sources that report a value for the same combination of fields. Note that these are unweighted means of estimates that differ in method and sample period, and that many of them rest on a single source.

# %%
aggregated = tedf.aggregate(expand_not_specified=False)

display(
    aggregated
    .pivot(
        index=["fuel", "variable", "region", "sector", "resource", "price_type"],
        columns="timeframe",
        values="value",
    )
    .reindex(columns=list(tedf.fields["timeframe"].codes) + ["N/S"])
    .dropna(axis=1, how="all")
    .map(lambda x: float(f"{x:.3g}") if not pd.isnull(x) else x)
    .fillna("")
)

# %% [markdown]
# ## Estimates by source

# %% [markdown]
# The figure below compares the elasticities reported by the different sources, with one panel for each combination of fuel and variable. The colour of the markers indicates the time frame, and the marker shape indicates the sector. Error bars show the uncertainty, where given by the source. All remaining information, in particular the region (or country) and, where specified, the price type and resource type, is shown when hovering over a data point.

# %%
colours = {
    "short-run": "#E69F00",
    "medium-run": "#009E73",
    "long-run": "#0072B2",
    "N/S": "#999999",
}
symbols = {
    "economy": "circle",
    "household": "square",
    "industry": "diamond",
    "transport": "triangle-up",
    "power": "triangle-down",
    "services": "pentagon",
    "non-transport": "hexagon",
}

df_plot = tedf.normalise()
df_plot["uncertainty"] = pd.to_numeric(df_plot["uncertainty"], errors="coerce")
df_plot["hover"] = (
    "<b>" + df_plot["source"] + "</b><br>"
    + "Value: " + df_plot["value"].map("{:.3g}".format)
    + df_plot["uncertainty"].map(lambda x: "" if pd.isnull(x) else f" ± {x:.2g}") + "<br>"
    + "Region: " + df_plot["region"] + "<br>"
    + "Sector: " + df_plot["sector"] + "<br>"
    + "Time frame: " + df_plot["timeframe"] + "<br>"
    + "Price type: " + df_plot["price_type"] + "<br>"
    + "Resource: " + df_plot["resource"] + "<br>"
    + "Detail: " + df_plot["source_detail"].fillna("")
)

fuel_order = {fuel: i for i, fuel in enumerate(["Natural Gas", "Crude Oil"])}
variable_order = {"Demand": 0, "Supply": 1}
panels = sorted(
    df_plot[["fuel", "variable"]].drop_duplicates().itertuples(index=False, name=None),
    key=lambda p: (fuel_order.get(p[0], 99), p[0], variable_order.get(p[1], 99)),
)

panel_height = 420
height = panel_height * len(panels)
fig = make_subplots(
    rows=len(panels),
    cols=1,
    subplot_titles=[f"{fuel}: {variable.lower()}" for fuel, variable in panels],
    vertical_spacing=150 / height,
)

for row, (fuel, variable) in enumerate(panels, start=1):
    df_panel = df_plot.query("fuel==@fuel and variable==@variable")

    for (timeframe, sector), df_group in df_panel.groupby(["timeframe", "sector"]):
        colour = colours.get(timeframe, "#999999")
        fig.add_trace(
            go.Scatter(
                x=df_group["source"],
                y=df_group["value"],
                error_y=dict(
                    type="data",
                    array=df_group["uncertainty"].fillna(0),
                    color=colour,
                    thickness=1,
                    width=3,
                ),
                mode="markers",
                marker=dict(
                    color=colour,
                    symbol=symbols.get(sector, "star"),
                    size=10,
                    line=dict(color="white", width=0.5),
                ),
                text=df_group["hover"],
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            ),
            row=row,
            col=1,
        )

    fig.update_xaxes(
        categoryorder="array",
        categoryarray=sorted(df_panel["source"].unique(), key=str.lower),
        tickangle=-45,
        row=row,
        col=1,
    )
    fig.update_yaxes(title="Elasticity", zeroline=True, row=row, col=1)

# Legend entries (shown once) for the colours and marker shapes.
for timeframe, colour in colours.items():
    if timeframe in df_plot["timeframe"].values:
        fig.add_trace(
            go.Scatter(
                x=[None], y=[None], mode="markers", name=timeframe,
                marker=dict(color=colour, symbol="circle", size=10),
            ),
            row=1,
            col=1,
        )
for sector in df_plot["sector"].unique():
    fig.add_trace(
        go.Scatter(
            x=[None], y=[None], mode="markers", name=sector,
            marker=dict(color="#555555", symbol=symbols.get(sector, "star"), size=10),
        ),
        row=1,
        col=1,
    )

display(
    fig.update_layout(
        height=height,
        legend=dict(x=1.02, y=1, yanchor="top", itemclick=False, itemdoubleclick=False),
    )
)

# %% [markdown]
# ## Raw data

# %%
Markdown(f"""
The table below contains the raw data contained in this dataset. The raw data has not been normalised or harmonised
in any way and should closely resemble the data as it is reported by the respective sources. You can also find
this data in the GitHub repo in this file:
{link_public_github(var)}
""")

# %%
tedf.edit_data()
