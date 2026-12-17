"""Review public-service loads by state and year

Run with `marimo run public_services/_review/review.py` (or `marimo edit` to
change it). Needs `marimo` and `matplotlib`, which are not package
dependencies.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import functools

    import marimo as mo
    import matplotlib.pyplot as plt
    import pandas as pd

    from public_services import Annual, PublicServices
    from public_services.categories import CATEGORIES
    return Annual, CATEGORIES, PublicServices, functools, mo, pd, plt


@app.cell
def _(mo):
    mo.md("""
    # Public-service load review

    Choose a state and year, optionally one county, then the columns to plot.
    Hourly loads come from `PublicServices` (MW); annual energy from `Annual`
    (GWh/yr, the same in every year).
    """)
    return


@app.cell
def _(Annual, CATEGORIES, PublicServices):
    COUNTIES = Annual()
    STATES = sorted(COUNTIES.ST.unique())
    BREAKDOWNS = {
        "category": {x:[x] for x in CATEGORIES},
        "service group": {x.removeprefix("elec_"):y for x,y in PublicServices.GROUPS.items()},
        "loads sector": {x.removeprefix("elec_"):y for x,y in PublicServices.SECTORS.items()},
        }
    RESOLUTIONS = {"hourly":None,"daily":"1D","weekly":"7D","monthly":"MS"}
    return BREAKDOWNS, COUNTIES, RESOLUTIONS, STATES


@app.cell
def _(STATES, mo):
    state = mo.ui.dropdown(options=STATES,value="CA",label="State")
    year = mo.ui.number(start=1980,stop=2100,step=1,value=2018,label="Year")
    return state, year


@app.cell
def _(COUNTIES, mo, state):
    _counties = COUNTIES[COUNTIES.ST == state.value]
    county = mo.ui.dropdown(
        options={"(all counties)":None} | {f"{y} ({x})":x for x,y in _counties.county.items()},
        value="(all counties)",
        label="County",
        )
    return (county,)


@app.cell
def _(BREAKDOWNS, RESOLUTIONS, mo):
    breakdown = mo.ui.dropdown(options=list(BREAKDOWNS),value="service group",label="Columns by")
    resolution = mo.ui.dropdown(options=list(RESOLUTIONS),value="daily",label="Resolution (mean MW)")
    stacked = mo.ui.switch(value=True,label="Stack")
    return breakdown, resolution, stacked


@app.cell
def _(BREAKDOWNS, breakdown, mo):
    columns = mo.ui.multiselect(
        options=list(BREAKDOWNS[breakdown.value]),
        value=list(BREAKDOWNS[breakdown.value]),
        label="Columns",
        )
    return (columns,)


@app.cell
def _(breakdown, columns, county, mo, resolution, stacked, state, year):
    mo.vstack([
        mo.hstack([state,county,year],justify="start"),
        mo.hstack([breakdown,columns],justify="start"),
        mo.hstack([resolution,stacked],justify="start"),
        ])
    return


@app.cell
def _(CATEGORIES, COUNTIES, PublicServices, functools, pd):
    @functools.lru_cache(maxsize=16)
    def hourly(state,county,year):
        """Hourly MW by category, summed over the selected counties"""
        fips = [county] if county else list(COUNTIES.index[COUNTIES.ST == state])
        collect = {x:[x] for x in CATEGORIES}
        total = None
        for code in fips:
            data = PublicServices(state,code,year,collect=collect)[[f"{x}_MW" for x in CATEGORIES]]
            total = data if total is None else total + data
        total.columns = list(CATEGORIES)
        return total

    def annual(state,county):
        """Annual GWh by category, summed over the selected counties"""
        data = COUNTIES[COUNTIES.index == county] if county else COUNTIES[COUNTIES.ST == state]
        return pd.Series({x:data[f"{x}_GWh"].sum() for x in CATEGORIES})
    return annual, hourly


@app.cell
def _(
    BREAKDOWNS,
    RESOLUTIONS,
    annual,
    breakdown,
    columns,
    county,
    hourly,
    mo,
    pd,
    resolution,
    state,
    year,
):
    if year.value is None:
        mo.stop(True,mo.md("Enter a year."))
    with mo.status.spinner(title=f"Building hourly loads for {state.value} {year.value}..."):
        _hourly = hourly(state.value,county.value,int(year.value))
    _groups = BREAKDOWNS[breakdown.value]
    _selected = [x for x in _groups if x in columns.value]
    data = pd.DataFrame({x:_hourly[_groups[x]].sum(axis=1) for x in _selected},index=_hourly.index)
    _freq = RESOLUTIONS[resolution.value]
    plotdata = data.resample(_freq).mean() if _freq else data
    _energy = annual(state.value,county.value)
    summary = pd.DataFrame({
        "annual GWh (Annual)": {x:_energy[_groups[x]].sum() for x in _selected},
        "annual GWh (hourly sum)": data.sum().div(1e3),
        "mean MW": data.mean(),
        "peak MW": data.max(),
        }).round(2)
    summary.index.name = breakdown.value
    return data, plotdata, summary


@app.cell
def _(
    BREAKDOWNS,
    COUNTIES,
    breakdown,
    county,
    plotdata,
    plt,
    resolution,
    stacked,
    state,
    year,
):
    # Reference categorical palette (dataviz skill), assigned by fixed position
    # in the breakdown so a column keeps its color when others are deselected;
    # slots past eight reuse slots 1-2 with a hatch.
    _palette = ["#257de0","#f47230","#00b894","#f2a600","#ee7fac","#008a17","#6a4ce2","#ec4647"]
    _order = list(BREAKDOWNS[breakdown.value])
    _style = {x:(_palette[n % 8],"//" if n >= 8 else None) for n,x in enumerate(_order)}
    _names = list(plotdata.columns)

    fig,ax = plt.subplots(figsize=(11,5))
    if not _names:
        ax.text(0.5,0.5,"No columns selected",ha="center",va="center",transform=ax.transAxes)
    elif stacked.value:
        _areas = ax.stackplot(plotdata.index,plotdata.T.values,
            labels=_names,colors=[_style[x][0] for x in _names],
            edgecolor="white",linewidth=1)
        for _area,_name in zip(_areas,_names):
            if _style[_name][1]:
                _area.set_hatch(_style[_name][1])
    else:
        for _name in _names:
            ax.plot(plotdata.index,plotdata[_name],label=_name,color=_style[_name][0],
                linewidth=1.5,linestyle="--" if _style[_name][1] else "-")
    _where = state.value if county.value is None else f"{COUNTIES.county[county.value]} {state.value}"
    ax.set_title(f"{_where} public-service load, {year.value} ({resolution.value} mean)",loc="left")
    ax.set_ylabel("MW")
    ax.set_ylim(bottom=0)
    ax.margins(x=0)
    ax.grid(axis="y",color="#dddddd",linewidth=0.8)
    ax.set_axisbelow(True)
    for _side in ("top","right"):
        ax.spines[_side].set_visible(False)
    if len(_names) > 1:
        ax.legend(loc="upper left",bbox_to_anchor=(1.01,1),frameon=False)
    fig.tight_layout()
    fig
    return


@app.cell
def _(mo, summary):
    mo.vstack([
        mo.md("### Annual energy of the selected columns"),
        mo.md("The two GWh columns should agree to rounding."),
        mo.ui.table(summary,selection=None),
        ])
    return


@app.cell
def _(data, mo):
    mo.accordion({"Hourly data (MW)":mo.ui.table(data.round(3),selection=None,page_size=24)})
    return


if __name__ == "__main__":
    app.run()
