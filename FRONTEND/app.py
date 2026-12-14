# """AgentWeather dashboard (Streamlit)."""

# import sys
# from pathlib import Path

# import numpy as np
# import pandas as pd
# import html

# import plotly.express as px
# import plotly.graph_objects as go
# import plotly.io as pio
# import streamlit as st

# sys.path.insert(0, str(Path(__file__).resolve().parent))

# import data_access as da  # noqa: E402

# st.set_page_config(page_title="AgentWeather", page_icon="🌤️", layout="wide")

# # ------------------------------------------------------------------ styling
# ACCENT = "#4f8df7"
# COLORWAY = ["#4f8df7", "#f7a14f", "#34c38f", "#a76ff2", "#f46a6a", "#2bb8c7", "#e6c229", "#8a94a6"]

# pio.templates["agentweather"] = go.layout.Template(
#     layout=dict(
#         colorway=COLORWAY,
#         font=dict(family="Inter, system-ui, sans-serif", size=13),
#         paper_bgcolor="rgba(0,0,0,0)",
#         plot_bgcolor="rgba(0,0,0,0)",
#         xaxis=dict(gridcolor="rgba(128,128,128,0.15)", zeroline=False, linecolor="rgba(128,128,128,0.3)"),
#         yaxis=dict(gridcolor="rgba(128,128,128,0.15)", zeroline=False, linecolor="rgba(128,128,128,0.3)"),
#         title=dict(font=dict(size=15)),
#         margin=dict(l=10, r=10, t=45, b=10),
#         legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
#         hoverlabel=dict(font_size=12),
#     )
# )
# pio.templates.default = "agentweather"
# px.defaults.template = "agentweather"

# st.markdown("""
# <style>
# @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
# html, body, [class*="css"], .stMarkdown, .stDataFrame { font-family: 'Inter', system-ui, sans-serif; }
# .block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }
# #MainMenu, footer { visibility: hidden; }

# /* hero */
# .aw-hero { padding: 26px 30px; border-radius: 18px; color: #fff; margin-bottom: 14px;
#   background: linear-gradient(135deg, #1f3c88 0%, #4f8df7 55%, #5bc0eb 100%);
#   box-shadow: 0 8px 24px rgba(31,60,136,0.25); }
# .aw-hero h1 { margin: 0; font-size: 2rem; font-weight: 700; letter-spacing: -0.5px; color: #fff; padding: 0; }
# .aw-hero p { margin: 6px 0 14px 0; opacity: 0.9; font-size: 0.98rem; }
# .aw-pill { display: inline-block; padding: 4px 12px; margin: 0 8px 4px 0; border-radius: 999px;
#   background: rgba(255,255,255,0.18); font-size: 0.8rem; font-weight: 500; backdrop-filter: blur(4px); }

# /* tabs */
# .stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid rgba(128,128,128,0.25); }
# .stTabs [data-baseweb="tab"] { height: 44px; padding: 0 16px; border-radius: 10px 10px 0 0; font-weight: 500; }
# .stTabs [aria-selected="true"] { color: #4f8df7 !important; font-weight: 600; }

# /* headings */
# h2, h3 { font-weight: 650 !important; letter-spacing: -0.3px; }
# h3 { margin-top: 1.4rem !important; }

# /* forecast cards */
# .aw-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 8px 0 18px 0; }
# @media (max-width: 1000px) { .aw-grid { grid-template-columns: repeat(2, 1fr); } }
# .aw-card { padding: 16px 18px; border-radius: 16px; border: 1px solid rgba(128,128,128,0.22);
#   background: rgba(128,128,128,0.07); transition: transform .15s ease, box-shadow .15s ease; }
# .aw-card:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0,0,0,0.12); }
# .aw-card .ic { font-size: 1.5rem; }
# .aw-card .lb { font-size: 0.78rem; text-transform: uppercase; letter-spacing: .6px; opacity: .65; margin-top: 4px; font-weight: 600; }
# .aw-card .vl { font-size: 1.6rem; font-weight: 700; margin-top: 2px; letter-spacing: -0.5px; }
# .aw-card .sb { font-size: 0.82rem; margin-top: 4px; opacity: .8; }
# .aw-chip { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; margin-top: 8px; }
# .aw-up { background: rgba(244,106,106,0.16); color: #e04f4f; }
# .aw-down { background: rgba(52,195,143,0.18); color: #1f9d6f; }
# .aw-flat { background: rgba(128,128,128,0.18); }

# /* alerts */
# .aw-alert { padding: 12px 16px; border-radius: 12px; margin: 10px 0 4px 0; font-weight: 600;
#   border-left: 6px solid; }
# .aw-watch { background: rgba(247,200,79,0.16); border-color: #f7c84f; }
# .aw-warning { background: rgba(247,161,79,0.18); border-color: #f7a14f; }
# .aw-severe { background: rgba(244,106,106,0.18); border-color: #f46a6a; }

# /* built-in widgets */
# [data-testid="stMetric"] { padding: 14px 16px; border-radius: 14px; border: 1px solid rgba(128,128,128,0.22);
#   background: rgba(128,128,128,0.07); }
# [data-testid="stMetricLabel"] { opacity: .7; font-weight: 600; }
# [data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid rgba(128,128,128,0.2); }
# [data-testid="stExpander"] { border-radius: 12px; border: 1px solid rgba(128,128,128,0.22); }
# [data-testid="stAlert"] { border-radius: 12px; }
# .stButton > button { border-radius: 10px; font-weight: 600; border: 1px solid rgba(79,141,247,0.5); }
# .stButton > button:hover { border-color: #4f8df7; color: #4f8df7; }
# .aw-report { padding: 18px 22px; border-radius: 16px; border: 1px solid rgba(128,128,128,0.22);
#   background: rgba(79,141,247,0.06); }
# </style>
# """, unsafe_allow_html=True)

# CITY = da.secret("CITY_NAME") or "Lahore"

# # key in the agent state -> (label, unit, column of the observations)
# METRICS = {
#     "temperature": ("Temperature", "°C", "temperature"),
#     "aqi": ("Air quality (AQI)", "", "AQI"),
#     "precipitation": ("Precipitation", "mm/h", "precipitation"),
#     "rain_probability": ("Rain probability", "%", "rain_flag"),
#     "humidity": ("Humidity", "%", "humidity"),
#     "uv_index": ("UV index", "", "uv_index"),
#     "wind_speed": ("Wind speed", "m/s", "wind_speed"),
#     "wind_direction": ("Wind direction", "°", "wind_direction"),
# }

# SEVERITY_ICON = {"watch": "🟡", "warning": "🟠", "severe": "🔴"}

# METRIC_ICON = {
#     "temperature": "🌡️", "aqi": "😷", "precipitation": "🌧️", "rain_probability": "☔",
#     "humidity": "💧", "uv_index": "🔆", "wind_speed": "💨", "wind_direction": "🧭",
# }


# def forecast_card(icon, label, value, sub="", delta=None):
#     chip = ""
#     if delta is not None:
#         cls = "aw-up" if delta > 0.05 else "aw-down" if delta < -0.05 else "aw-flat"
#         arrow = "▲" if delta > 0.05 else "▼" if delta < -0.05 else "■"
#         chip = f'<span class="aw-chip {cls}">{arrow} {delta:+.1f} vs now</span>'
#     sub_html = f'<div class="sb">{html.escape(sub)}</div>' if sub else ""
#     return (f'<div class="aw-card"><div class="ic">{icon}</div>'
#             f'<div class="lb">{html.escape(label)}</div>'
#             f'<div class="vl">{html.escape(value)}</div>{sub_html}{chip}</div>')

# COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
#            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


# def compass(deg):
#     return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


# @st.cache_data(ttl=600, show_spinner="Loading data from the Feature Store...")
# def load():
#     # Fallback chain: Hopsworks -> GitHub mirror (real data) -> demo data
#     errors = []

#     if da.live_enabled():
#         try:
#             return da.load_live()
#         except Exception as error:
#             errors.append(f"Hopsworks: {error}")

#     if da.mirror_enabled():
#         try:
#             data = da.load_mirror()
#             data["error"] = "; ".join(errors)
#             return data
#         except Exception as error:
#             errors.append(f"mirror: {error}")

#     data = da.load_demo()
#     data["error"] = "; ".join(errors)
#     return data


# def to_local(series):
#     return pd.to_datetime(series, utc=True).dt.tz_convert(da.TIMEZONE)


# def aqi_label(v):
#     for limit, name in [(50, "Good"), (100, "Moderate"), (150, "Unhealthy for sensitive groups"),
#                         (200, "Unhealthy"), (300, "Very unhealthy")]:
#         if v <= limit:
#             return name
#     return "Hazardous"


# data = load()
# state = data.get("state", {})
# obs = data["observations"].copy()
# obs = obs.rename(columns={k: v for k, v in da.OBS_COLUMNS.items() if k in obs.columns and k != v})
# obs["timestamp"] = to_local(obs["timestamp"])
# obs = obs.sort_values("timestamp")
# if "precipitation" in obs:
#     obs["rain_flag"] = (obs["precipitation"] >= 0.1) * 100.0

# MODE_LABEL = {"live": "🟢 Live · Hopsworks", "mirror": "🟠 Fallback · GitHub mirror", "demo": "🟣 Demo data"}
# st.markdown(
#     f'''<div class="aw-hero"><h1>🌤️ AgentWeather · {html.escape(CITY)}</h1>
#     <p>24-hour forecasts of weather and air quality, made by a LangGraph agent system.</p>
#     <span class="aw-pill">{MODE_LABEL.get(data["mode"], data["mode"])}</span>
#     <span class="aw-pill">🕒 Updated {html.escape(str(state.get("updated_at", "n/a")))} UTC</span>
#     <span class="aw-pill">🎯 Forecast for {html.escape(str(state.get("target_time", "n/a")))}</span></div>''',
#     unsafe_allow_html=True)

# if data["mode"] == "demo":
#     st.warning("DEMO DATA: Hopsworks and the data mirror are not available, so this is synthetic data."
#                + (f" ({data['error']})" if data.get("error") else ""))
# elif data["mode"] == "mirror":
#     st.info("Hopsworks Feature Store is not reachable"
#             + (f" ({data['error'][:120]})" if data.get("error") else " (no keys set)")
#             + ". Showing the real data of the GitHub mirror (fallback store).")

# if st.button("🔄 Refresh data"):
#     st.cache_data.clear()
#     st.rerun()

# tabs = st.tabs(["🌤️ Forecast", "🤖 Agent Activity", "📊 EDA", "🔍 Explainability",
#                 "📉 Drift & Models", "⚠️ Failed Agent Calls"])

# # ---------------------------------------------------------------- Forecast
# with tabs[0]:
#     forecast = state.get("forecast", {})
#     if not forecast:
#         st.info("No forecast yet. Run the hourly workflow first.")
#     else:
#         st.subheader("Forecast for the next 24 hours")
#         card_html = []
#         for key, (label, unit, column) in METRICS.items():
#             value = forecast.get(key)
#             if value is None:
#                 continue
#             current = obs[column].dropna().iloc[-1] if column in obs and obs[column].notna().any() else None
#             shown, sub = f"{value:.1f} {unit}".strip(), ""
#             if key == "wind_direction":
#                 shown, sub = f"{compass(value)}", f"{value:.0f}°"
#             if key == "aqi":
#                 shown, sub = f"{value:.0f}", aqi_label(value)
#             delta = None
#             if current is not None and key != "wind_direction":
#                 delta = float(value - current)
#             card_html.append(forecast_card(METRIC_ICON.get(key, "•"), label, shown, sub, delta))
#         st.markdown(f'<div class="aw-grid">{"".join(card_html)}</div>', unsafe_allow_html=True)

#         st.subheader("Observed last 72 hours and the forecast")
#         recent = obs[obs["timestamp"] >= obs["timestamp"].max() - pd.Timedelta(hours=72)]
#         target = pd.Timestamp(state["target_time"]) if state.get("target_time") else None
#         if target is not None:
#             target = target.tz_localize("UTC") if target.tzinfo is None else target
#             target = target.tz_convert(da.TIMEZONE)
#         chart_cols = st.columns(2)
#         for i, (key, (label, unit, column)) in enumerate(METRICS.items()):
#             if column not in recent or key not in forecast:
#                 continue
#             fig = go.Figure()
#             fig.add_scatter(x=recent["timestamp"], y=recent[column], mode="lines", name="observed",
#                             line=dict(width=2.5, color=ACCENT), fill="tozeroy",
#                             fillcolor="rgba(79,141,247,0.08)")
#             if target is not None:
#                 fig.add_scatter(x=[target], y=[forecast[key]], mode="markers", name="forecast +24h",
#                                 marker=dict(size=15, symbol="star", color="#f46a6a",
#                                             line=dict(width=1, color="white")))
#             fig.update_layout(title=f"{METRIC_ICON.get(key, '')} {label} {('(' + unit + ')') if unit else ''}",
#                               height=290, hovermode="x unified")
#             chart_cols[i % 2].plotly_chart(fig, width="stretch")

#     st.subheader("Weather report")
#     if state.get("weather_report"):
#         st.caption(f"Written by: {state.get('report_source', '?')} | {state.get('report_generated_at', '')}")
#         st.markdown('<div class="aw-report">', unsafe_allow_html=True)
#         st.markdown(state["weather_report"])
#         st.markdown('</div>', unsafe_allow_html=True)
#     else:
#         st.info("No report yet.")
#     reports = data.get("weather_report_log", pd.DataFrame())
#     if len(reports) > 1:
#         with st.expander("Earlier reports"):
#             for _, row in reports.sort_values("report_time", ascending=False).iloc[1:6].iterrows():
#                 st.caption(f"{row['report_time']} | written by {row['source']}")
#                 st.markdown(str(row["report"]))
#                 st.divider()

# # ---------------------------------------------------------- Agent Activity
# with tabs[1]:
#     st.subheader("Current alerts")
#     details = state.get("alert_details") or []
#     if not details:
#         st.success("No hazards are forecast for the next 24 hours.")
#     for item in sorted(details, key=lambda d: -["watch", "warning", "severe"].index(d["severity"])):
#         texts = state.get("warnings", {}).get(item["alert"], {})
#         st.markdown(
#             f'<div class="aw-alert aw-{item["severity"]}">{SEVERITY_ICON.get(item["severity"], "")} '
#             f'{html.escape(str(item["alert"]))} · {html.escape(str(item["severity"]).title())}</div>',
#             unsafe_allow_html=True)
#         with st.expander("Details and advice", expanded=True):
#             st.write(f"Forecast {item['metric']}: **{item['value']:.1f}**")
#             if texts:
#                 a, b, c = st.columns(3)
#                 a.markdown("**General public**\n\n" + texts.get("general_public", ""))
#                 b.markdown("**Sensitive groups**\n\n" + texts.get("sensitive_groups", ""))
#                 c.markdown("**Outdoor workers**\n\n" + texts.get("outdoor_workers", ""))
#     if state.get("warning_source"):
#         st.caption(f"Alert texts written by: {state['warning_source']}")

#     runs = data["agent_run_log"]
#     calls = data["agent_call_log"]
#     left, right = st.columns(2)
#     with left:
#         st.subheader("Agent decisions (latest runs)")
#         if runs.empty:
#             st.info("No runs logged yet.")
#         else:
#             view = runs.sort_values("started_at", ascending=False).head(40).copy()
#             view["started_at"] = to_local(view["started_at"]).dt.strftime("%m-%d %H:%M")
#             st.dataframe(view[["started_at", "trigger", "agent", "status", "duration_seconds", "message"]],
#                          hide_index=True, width="stretch")
#     with right:
#         st.subheader("LLM calls")
#         if calls.empty:
#             st.info("No LLM calls logged yet.")
#         else:
#             ok = (calls["status"] == "success").mean() * 100
#             m = st.columns(3)
#             m[0].metric("Calls", len(calls))
#             m[1].metric("Success rate", f"{ok:.0f}%")
#             m[2].metric("Avg latency", f"{calls['latency_seconds'].mean():.1f} s")
#             by_agent = calls.groupby("agent").agg(
#                 calls=("call_id", "count"),
#                 failed=("status", lambda s: int((s == "failed").sum())),
#                 avg_latency=("latency_seconds", "mean")).reset_index()
#             st.dataframe(by_agent.round(2), hide_index=True, width="stretch")

#     st.subheader("Alert history")
#     history = data["alert_log"]
#     if history.empty:
#         st.info("No alerts have been issued yet.")
#     else:
#         view = history.sort_values("alert_time", ascending=False).head(50).copy()
#         view["alert_time"] = to_local(view["alert_time"]).dt.strftime("%m-%d %H:%M")
#         st.dataframe(view[["alert_time", "alert", "severity", "forecast_value", "source"]],
#                      hide_index=True, width="stretch")

# # --------------------------------------------------------------------- EDA
# with tabs[2]:
#     eda = da.read_artifact_json("eda.json")
#     st.subheader("Exploratory data analysis")
#     if not eda:
#         st.info("The EDA summary is created by the training pipeline.")
#     else:
#         st.caption(f"{eda['rows']} hourly rows, {eda['period'][0][:10]} to {eda['period'][1][:10]}")
#         metric = st.selectbox("Metric", list(eda["stats"]), key="eda_metric")
#         s = eda["stats"][metric]
#         st.dataframe(pd.DataFrame([s]).round(2), hide_index=True, width="stretch")
#         a, b = st.columns(2)
#         h = eda["histograms"][metric]
#         mids = [(x + y) / 2 for x, y in zip(h["edges"][:-1], h["edges"][1:])]
#         a.plotly_chart(px.bar(x=mids, y=h["counts"], title=f"Distribution of {metric}",
#                               labels={"x": metric, "y": "hours"}), width="stretch")
#         b.plotly_chart(px.line(x=range(24), y=eda["hourly_profile"][metric],
#                                title=f"{metric}: average by hour of day",
#                                labels={"x": "hour", "y": metric}), width="stretch")
#         d = eda["daily_mean"][metric]
#         st.plotly_chart(px.line(x=d["dates"], y=d["values"], title=f"{metric}: daily mean",
#                                 labels={"x": "date", "y": metric}), width="stretch")
#         corr = eda["correlation"]
#         st.plotly_chart(px.imshow(np.array(corr["values"], dtype=float), x=corr["columns"], y=corr["columns"],
#                                   zmin=-1, zmax=1, color_continuous_scale="RdBu_r", title="Correlation"),
#                         width="stretch")

# # ---------------------------------------------------------- Explainability
# with tabs[3]:
#     st.subheader("What drives the forecasts (SHAP)")
#     shap_df = da.read_artifact_csv("shap_feature_importance.csv")
#     if shap_df.empty:
#         st.info("SHAP values are created by the training pipeline.")
#     else:
#         metric = st.selectbox("Metric", sorted(shap_df["metric"].unique()), key="shap_metric")
#         part = shap_df[shap_df["metric"] == metric].nlargest(12, "mean_abs_shap")
#         st.plotly_chart(px.bar(part.iloc[::-1], x="mean_abs_shap", y="feature", orientation="h",
#                                title=f"Mean |SHAP| - {metric} (Random Forest)"), width="stretch")
#         for image in sorted((da.artifacts_dir() / "shap_plots").glob(f"*{metric}*.png")):
#             st.image(str(image), caption=image.name)
#     st.subheader("Explanation of the newest forecast (LIME)")
#     lime_df = da.read_artifact_csv("lime_explanations.csv")
#     if lime_df.empty:
#         st.info("LIME explanations are created by the training pipeline.")
#     else:
#         metric = st.selectbox("Metric", sorted(lime_df["metric"].unique()), key="lime_metric")
#         part = lime_df[lime_df["metric"] == metric]
#         st.plotly_chart(px.bar(part.iloc[::-1], x="weight", y="rule", orientation="h",
#                                title=f"LIME - {metric} (positive = raises the forecast)"),
#                         width="stretch")

# # ---------------------------------------------------------- Drift & Models
# with tabs[4]:
#     st.subheader("Drift events")
#     drift = data["drift_log"]
#     if drift.empty:
#         st.success("No drift event has been logged.")
#     else:
#         view = drift.sort_values("event_time", ascending=False).copy()
#         view["event_time"] = to_local(view["event_time"]).dt.strftime("%Y-%m-%d %H:%M")
#         st.dataframe(view[["event_time", "metric", "drift_type", "score", "threshold", "action_taken"]],
#                      hide_index=True, width="stretch")

#     checks = data["drift_checks"]
#     if not checks.empty:
#         st.subheader("Drift scores")
#         kind = st.radio("Type", ["data", "model"], horizontal=True,
#                         captions=["PSI (live vs training)", "recent MAE vs limit"])
#         part = checks[checks["drift_type"] == kind].copy()
#         part["check_time"] = to_local(part["check_time"])
#         fig = px.line(part, x="check_time", y="score", color="metric", markers=True)
#         if kind == "data":
#             fig.add_hline(y=0.25, line_dash="dash", annotation_text="PSI threshold")
#         st.plotly_chart(fig, width="stretch")

#     st.subheader("Model metrics (validation)")
#     comparison = da.read_artifact_csv("model_comparison.csv")
#     if comparison.empty:
#         st.info("Model metrics are created by the training pipeline.")
#     else:
#         st.caption("Every model against the naive baseline (the value of 24 hours before).")
#         st.dataframe(comparison.round(3), hide_index=True, width="stretch")
#         best = da.read_artifact_csv("best_models.csv")
#         if not best.empty:
#             st.markdown("**Selected model per metric**")
#             st.dataframe(best[["metric", "model", "MAE", "RMSE", "R2", "MAE_vs_naive_%", "beats_naive"]].round(3),
#                          hide_index=True, width="stretch")

#     runs = data["training_runs"]
#     if not runs.empty:
#         st.subheader("Training runs")
#         view = runs.sort_values("started_at", ascending=False).copy()
#         view["started_at"] = to_local(view["started_at"]).dt.strftime("%Y-%m-%d %H:%M")
#         st.dataframe(view[["started_at", "trigger", "request_id", "rows", "duration_seconds", "status"]],
#                      hide_index=True, width="stretch")

#     ledger = data["ledger"]
#     if not ledger.empty:
#         st.subheader("Forecast ledger (latest)")
#         view = ledger.sort_values("forecast_time", ascending=False).head(60).copy()
#         view["forecast_time"] = to_local(view["forecast_time"]).dt.strftime("%m-%d %H:%M")
#         view["target_time"] = to_local(view["target_time"]).dt.strftime("%m-%d %H:%M")
#         st.dataframe(view[["forecast_time", "target_time", "metric", "forecast", "unit", "model_name", "model_version"]]
#                      .round(2), hide_index=True, width="stretch")

# # -------------------------------------------------------- Failed Agent Calls
# with tabs[5]:
#     st.subheader("Fallbacks used (Hopsworks, models, LLM)")
#     fb = data.get("fallback_log", pd.DataFrame())
#     if fb.empty:
#         st.success("No fallback was needed so far.")
#     else:
#         st.caption("Every time a primary component failed and a fallback took over, "
#                    "nothing was lost: the system kept running.")
#         summary = fb.groupby(["component", "primary", "fallback"]).size().reset_index(name="times")
#         st.dataframe(summary, hide_index=True, width="stretch")
#     st.subheader("Failed LLM calls")
#     failures = data["llm_failure_log"]
#     if failures.empty:
#         st.success("No failed LLM call has been logged.")
#     else:
#         m = st.columns(3)
#         m[0].metric("Failed calls", len(failures))
#         m[1].metric("Most common error", failures["error_type"].mode().iloc[0])
#         m[2].metric("Fallback used", failures["fallback"].mode().iloc[0])
#         counts = failures.groupby(["agent", "error_type"]).size().reset_index(name="count")
#         st.plotly_chart(px.bar(counts, x="agent", y="count", color="error_type"), width="stretch")
#         view = failures.sort_values("failure_time", ascending=False).copy()
#         view["failure_time"] = to_local(view["failure_time"]).dt.strftime("%Y-%m-%d %H:%M")
#         st.dataframe(view[["failure_time", "agent", "error_type", "error", "latency_seconds", "fallback"]],
#                      hide_index=True, width="stretch")
#         calls = data["agent_call_log"]
#         if not calls.empty:
#             st.markdown("**Prompt and response of the latest failed calls**")
#             bad = calls[calls["status"] == "failed"].sort_values("call_time", ascending=False).head(5)
#             for _, row in bad.iterrows():
#                 with st.expander(f"{row['agent']} - {row['error'][:80]}"):
#                     st.text("PROMPT\n" + str(row["prompt"])[:3000])
#                     st.text("RESPONSE\n" + str(row["response"])[:2000])



"""AgentWeather dashboard (Streamlit)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import html

import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

import data_access as da  # noqa: E402

st.set_page_config(page_title="AgentWeather", page_icon="🌤️", layout="wide")

# ------------------------------------------------------------------ styling
ACCENT = "#4f8df7"
COLORWAY = ["#4f8df7", "#f7a14f", "#34c38f", "#a76ff2", "#f46a6a", "#2bb8c7", "#e6c229", "#8a94a6"]

pio.templates["agentweather"] = go.layout.Template(
    layout=dict(
        colorway=COLORWAY,
        font=dict(family="Inter, system-ui, sans-serif", size=13),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="rgba(128,128,128,0.15)", zeroline=False, linecolor="rgba(128,128,128,0.3)"),
        yaxis=dict(gridcolor="rgba(128,128,128,0.15)", zeroline=False, linecolor="rgba(128,128,128,0.3)"),
        title=dict(font=dict(size=15)),
        margin=dict(l=10, r=10, t=45, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hoverlabel=dict(font_size=12),
    )
)
pio.templates.default = "agentweather"
px.defaults.template = "agentweather"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stDataFrame { font-family: 'Inter', system-ui, sans-serif; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }
#MainMenu, footer { visibility: hidden; }

/* hero */
.aw-hero { padding: 26px 30px; border-radius: 18px; color: #fff; margin-bottom: 14px;
  background: linear-gradient(135deg, #1f3c88 0%, #4f8df7 55%, #5bc0eb 100%);
  box-shadow: 0 8px 24px rgba(31,60,136,0.25); }
.aw-hero h1 { margin: 0; font-size: 2rem; font-weight: 700; letter-spacing: -0.5px; color: #fff; padding: 0; }
.aw-hero p { margin: 6px 0 14px 0; opacity: 0.9; font-size: 0.98rem; }
.aw-pill { display: inline-block; padding: 4px 12px; margin: 0 8px 4px 0; border-radius: 999px;
  background: rgba(255,255,255,0.18); font-size: 0.8rem; font-weight: 500; backdrop-filter: blur(4px); }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid rgba(128,128,128,0.25); }
.stTabs [data-baseweb="tab"] { height: 44px; padding: 0 16px; border-radius: 10px 10px 0 0; font-weight: 500; }
.stTabs [aria-selected="true"] { color: #4f8df7 !important; font-weight: 600; }

/* headings */
h2, h3 { font-weight: 650 !important; letter-spacing: -0.3px; }
h3 { margin-top: 1.4rem !important; }

/* forecast cards */
.aw-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 8px 0 18px 0; }
@media (max-width: 1000px) { .aw-grid { grid-template-columns: repeat(2, 1fr); } }
.aw-card { padding: 16px 18px; border-radius: 16px; border: 1px solid rgba(128,128,128,0.22);
  background: rgba(128,128,128,0.07); transition: transform .15s ease, box-shadow .15s ease; }
.aw-card:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0,0,0,0.12); }
.aw-card .ic { font-size: 1.5rem; }
.aw-card .lb { font-size: 0.78rem; text-transform: uppercase; letter-spacing: .6px; opacity: .65; margin-top: 4px; font-weight: 600; }
.aw-card .vl { font-size: 1.6rem; font-weight: 700; margin-top: 2px; letter-spacing: -0.5px; }
.aw-card .sb { font-size: 0.82rem; margin-top: 4px; opacity: .8; }
.aw-chip { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; margin-top: 8px; }
.aw-up { background: rgba(244,106,106,0.16); color: #e04f4f; }
.aw-down { background: rgba(52,195,143,0.18); color: #1f9d6f; }
.aw-flat { background: rgba(128,128,128,0.18); }

/* alerts */
.aw-alert { padding: 12px 16px; border-radius: 12px; margin: 10px 0 4px 0; font-weight: 600;
  border-left: 6px solid; }
.aw-watch { background: rgba(247,200,79,0.16); border-color: #f7c84f; }
.aw-warning { background: rgba(247,161,79,0.18); border-color: #f7a14f; }
.aw-severe { background: rgba(244,106,106,0.18); border-color: #f46a6a; }

/* built-in widgets */
[data-testid="stMetric"] { padding: 14px 16px; border-radius: 14px; border: 1px solid rgba(128,128,128,0.22);
  background: rgba(128,128,128,0.07); }
[data-testid="stMetricLabel"] { opacity: .7; font-weight: 600; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid rgba(128,128,128,0.2); }
[data-testid="stExpander"] { border-radius: 12px; border: 1px solid rgba(128,128,128,0.22); }
[data-testid="stAlert"] { border-radius: 12px; }
.stButton > button { border-radius: 10px; font-weight: 600; border: 1px solid rgba(79,141,247,0.5); }
.stButton > button:hover { border-color: #4f8df7; color: #4f8df7; }
.aw-report { padding: 18px 22px; border-radius: 16px; border: 1px solid rgba(128,128,128,0.22);
  background: rgba(79,141,247,0.06); }
</style>
""", unsafe_allow_html=True)

CITY = da.secret("CITY_NAME") or "Lahore"

# key in the agent state -> (label, unit, column of the observations)
METRICS = {
    "temperature": ("Temperature", "°C", "temperature"),
    "aqi": ("Air quality (AQI)", "", "AQI"),
    "precipitation": ("Precipitation", "mm/h", "precipitation"),
    "rain_probability": ("Rain probability", "%", "rain_flag"),
    "humidity": ("Humidity", "%", "humidity"),
    "uv_index": ("UV index", "", "uv_index"),
    "wind_speed": ("Wind speed", "m/s", "wind_speed"),
    "wind_direction": ("Wind direction", "°", "wind_direction"),
}

SEVERITY_ICON = {"watch": "🟡", "warning": "🟠", "severe": "🔴"}

METRIC_ICON = {
    "temperature": "🌡️", "aqi": "😷", "precipitation": "🌧️", "rain_probability": "☔",
    "humidity": "💧", "uv_index": "🔆", "wind_speed": "💨", "wind_direction": "🧭",
}


def forecast_card(icon, label, value, sub="", delta=None):
    chip = ""
    if delta is not None:
        cls = "aw-up" if delta > 0.05 else "aw-down" if delta < -0.05 else "aw-flat"
        arrow = "▲" if delta > 0.05 else "▼" if delta < -0.05 else "■"
        chip = f'<span class="aw-chip {cls}">{arrow} {delta:+.1f} vs now</span>'
    sub_html = f'<div class="sb">{html.escape(sub)}</div>' if sub else ""
    return (f'<div class="aw-card"><div class="ic">{icon}</div>'
            f'<div class="lb">{html.escape(label)}</div>'
            f'<div class="vl">{html.escape(value)}</div>{sub_html}{chip}</div>')

COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


def compass(deg):
    return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


@st.cache_data(ttl=600, show_spinner=False)
def load():
    # Fallback chain: Hopsworks -> GitHub mirror (real data) -> demo data
    errors = []

    if da.live_enabled():
        try:
            return da.load_live()
        except Exception as error:
            errors.append(f"Hopsworks: {error}")

    if da.mirror_enabled():
        try:
            data = da.load_mirror()
            data["error"] = "; ".join(errors)
            return data
        except Exception as error:
            errors.append(f"mirror: {error}")

    data = da.load_demo()
    data["error"] = "; ".join(errors)
    return data


def to_local(series):
    return pd.to_datetime(series, utc=True).dt.tz_convert(da.TIMEZONE)


def aqi_label(v):
    for limit, name in [(50, "Good"), (100, "Moderate"), (150, "Unhealthy for sensitive groups"),
                        (200, "Unhealthy"), (300, "Very unhealthy")]:
        if v <= limit:
            return name
    return "Hazardous"


# A visible loading screen: the first load (Hopsworks login and about ten
# tables) can take half a minute, and the cache makes later loads instant.
loader = st.empty()
loader.markdown("""
<style>
@keyframes aw-spin { to { transform: rotate(360deg); } }
@keyframes aw-pulse { 0%, 100% { opacity: .45; } 50% { opacity: 1; } }
.aw-loader { display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 90px 20px; }
.aw-ring { width: 64px; height: 64px; border-radius: 50%; border: 5px solid rgba(79,141,247,0.2);
  border-top-color: #4f8df7; animation: aw-spin 0.9s linear infinite; margin-bottom: 22px; }
.aw-loader h2 { margin: 0 0 6px 0; font-weight: 650; }
.aw-loader p { margin: 0; opacity: .7; animation: aw-pulse 1.8s ease-in-out infinite; }
.aw-loader small { margin-top: 14px; opacity: .5; }
</style>
<div class="aw-loader">
  <div class="aw-ring"></div>
  <h2>🌤️ Loading AgentWeather</h2>
  <p>Connecting to the Feature Store and fetching the latest forecast…</p>
  <small>The first load can take up to a minute. Later loads are instant.</small>
</div>
""", unsafe_allow_html=True)

data = load()
loader.empty()
state = data.get("state", {})
obs = data["observations"].copy()
obs = obs.rename(columns={k: v for k, v in da.OBS_COLUMNS.items() if k in obs.columns and k != v})
obs["timestamp"] = to_local(obs["timestamp"])
obs = obs.sort_values("timestamp")
if "precipitation" in obs:
    obs["rain_flag"] = (obs["precipitation"] >= 0.1) * 100.0

MODE_LABEL = {"live": "🟢 Live · Hopsworks", "mirror": "🟠 Fallback · GitHub mirror", "demo": "🟣 Demo data"}
st.markdown(
    f'''<div class="aw-hero"><h1>🌤️ AgentWeather · {html.escape(CITY)}</h1>
    <p>24-hour forecasts of weather and air quality, made by a LangGraph agent system.</p>
    <span class="aw-pill">{MODE_LABEL.get(data["mode"], data["mode"])}</span>
    <span class="aw-pill">🕒 Updated {html.escape(str(state.get("updated_at", "n/a")))} UTC</span>
    <span class="aw-pill">🎯 Forecast for {html.escape(str(state.get("target_time", "n/a")))}</span></div>''',
    unsafe_allow_html=True)

if data["mode"] == "demo":
    st.warning("DEMO DATA: Hopsworks and the data mirror are not available, so this is synthetic data."
               + (f" ({data['error']})" if data.get("error") else ""))
elif data["mode"] == "mirror":
    st.info("Hopsworks Feature Store is not reachable"
            + (f" ({data['error'][:120]})" if data.get("error") else " (no keys set)")
            + ". Showing the real data of the GitHub mirror (fallback store).")

if st.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

tabs = st.tabs(["🌤️ Forecast", "🤖 Agent Activity", "📊 EDA", "🔍 Explainability",
                "📉 Drift & Models", "⚠️ Failed Agent Calls"])

# ---------------------------------------------------------------- Forecast
with tabs[0]:
    forecast = state.get("forecast", {})
    if not forecast:
        st.info("No forecast yet. Run the hourly workflow first.")
    else:
        st.subheader("Forecast for the next 24 hours")
        card_html = []
        for key, (label, unit, column) in METRICS.items():
            value = forecast.get(key)
            if value is None:
                continue
            current = obs[column].dropna().iloc[-1] if column in obs and obs[column].notna().any() else None
            shown, sub = f"{value:.1f} {unit}".strip(), ""
            if key == "wind_direction":
                shown, sub = f"{compass(value)}", f"{value:.0f}°"
            if key == "aqi":
                shown, sub = f"{value:.0f}", aqi_label(value)
            delta = None
            if current is not None and key != "wind_direction":
                delta = float(value - current)
            card_html.append(forecast_card(METRIC_ICON.get(key, "•"), label, shown, sub, delta))
        st.markdown(f'<div class="aw-grid">{"".join(card_html)}</div>', unsafe_allow_html=True)

        st.subheader("Observed last 72 hours and the forecast")
        recent = obs[obs["timestamp"] >= obs["timestamp"].max() - pd.Timedelta(hours=72)]
        target = pd.Timestamp(state["target_time"]) if state.get("target_time") else None
        if target is not None:
            target = target.tz_localize("UTC") if target.tzinfo is None else target
            target = target.tz_convert(da.TIMEZONE)
        chart_cols = st.columns(2)
        for i, (key, (label, unit, column)) in enumerate(METRICS.items()):
            if column not in recent or key not in forecast:
                continue
            fig = go.Figure()
            fig.add_scatter(x=recent["timestamp"], y=recent[column], mode="lines", name="observed",
                            line=dict(width=2.5, color=ACCENT), fill="tozeroy",
                            fillcolor="rgba(79,141,247,0.08)")
            if target is not None:
                fig.add_scatter(x=[target], y=[forecast[key]], mode="markers", name="forecast +24h",
                                marker=dict(size=15, symbol="star", color="#f46a6a",
                                            line=dict(width=1, color="white")))
            fig.update_layout(title=f"{METRIC_ICON.get(key, '')} {label} {('(' + unit + ')') if unit else ''}",
                              height=290, hovermode="x unified")
            chart_cols[i % 2].plotly_chart(fig, width="stretch")

    st.subheader("Weather report")
    if state.get("weather_report"):
        st.caption(f"Written by: {state.get('report_source', '?')} | {state.get('report_generated_at', '')}")
        st.markdown('<div class="aw-report">', unsafe_allow_html=True)
        st.markdown(state["weather_report"])
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("No report yet.")
    reports = data.get("weather_report_log", pd.DataFrame())
    if len(reports) > 1:
        with st.expander("Earlier reports"):
            for _, row in reports.sort_values("report_time", ascending=False).iloc[1:6].iterrows():
                st.caption(f"{row['report_time']} | written by {row['source']}")
                st.markdown(str(row["report"]))
                st.divider()

# ---------------------------------------------------------- Agent Activity
with tabs[1]:
    st.subheader("Current alerts")
    details = state.get("alert_details") or []
    if not details:
        st.success("No hazards are forecast for the next 24 hours.")
    for item in sorted(details, key=lambda d: -["watch", "warning", "severe"].index(d["severity"])):
        texts = state.get("warnings", {}).get(item["alert"], {})
        st.markdown(
            f'<div class="aw-alert aw-{item["severity"]}">{SEVERITY_ICON.get(item["severity"], "")} '
            f'{html.escape(str(item["alert"]))} · {html.escape(str(item["severity"]).title())}</div>',
            unsafe_allow_html=True)
        with st.expander("Details and advice", expanded=True):
            st.write(f"Forecast {item['metric']}: **{item['value']:.1f}**")
            if texts:
                a, b, c = st.columns(3)
                a.markdown("**General public**\n\n" + texts.get("general_public", ""))
                b.markdown("**Sensitive groups**\n\n" + texts.get("sensitive_groups", ""))
                c.markdown("**Outdoor workers**\n\n" + texts.get("outdoor_workers", ""))
    if state.get("warning_source"):
        st.caption(f"Alert texts written by: {state['warning_source']}")

    runs = data["agent_run_log"]
    calls = data["agent_call_log"]
    left, right = st.columns(2)
    with left:
        st.subheader("Agent decisions (latest runs)")
        if runs.empty:
            st.info("No runs logged yet.")
        else:
            view = runs.sort_values("started_at", ascending=False).head(40).copy()
            view["started_at"] = to_local(view["started_at"]).dt.strftime("%m-%d %H:%M")
            st.dataframe(view[["started_at", "trigger", "agent", "status", "duration_seconds", "message"]],
                         hide_index=True, width="stretch")
    with right:
        st.subheader("LLM calls")
        if calls.empty:
            st.info("No LLM calls logged yet.")
        else:
            ok = (calls["status"] == "success").mean() * 100
            m = st.columns(3)
            m[0].metric("Calls", len(calls))
            m[1].metric("Success rate", f"{ok:.0f}%")
            m[2].metric("Avg latency", f"{calls['latency_seconds'].mean():.1f} s")
            by_agent = calls.groupby("agent").agg(
                calls=("call_id", "count"),
                failed=("status", lambda s: int((s == "failed").sum())),
                avg_latency=("latency_seconds", "mean")).reset_index()
            st.dataframe(by_agent.round(2), hide_index=True, width="stretch")

    st.subheader("Alert history")
    history = data["alert_log"]
    if history.empty:
        st.info("No alerts have been issued yet.")
    else:
        view = history.sort_values("alert_time", ascending=False).head(50).copy()
        view["alert_time"] = to_local(view["alert_time"]).dt.strftime("%m-%d %H:%M")
        st.dataframe(view[["alert_time", "alert", "severity", "forecast_value", "source"]],
                     hide_index=True, width="stretch")

# --------------------------------------------------------------------- EDA
with tabs[2]:
    eda = da.read_artifact_json("eda.json")
    st.subheader("Exploratory data analysis")
    if not eda:
        st.info("The EDA summary is created by the training pipeline.")
    else:
        st.caption(f"{eda['rows']} hourly rows, {eda['period'][0][:10]} to {eda['period'][1][:10]}")
        metric = st.selectbox("Metric", list(eda["stats"]), key="eda_metric")
        s = eda["stats"][metric]
        st.dataframe(pd.DataFrame([s]).round(2), hide_index=True, width="stretch")
        a, b = st.columns(2)
        h = eda["histograms"][metric]
        mids = [(x + y) / 2 for x, y in zip(h["edges"][:-1], h["edges"][1:])]
        a.plotly_chart(px.bar(x=mids, y=h["counts"], title=f"Distribution of {metric}",
                              labels={"x": metric, "y": "hours"}), width="stretch")
        b.plotly_chart(px.line(x=range(24), y=eda["hourly_profile"][metric],
                               title=f"{metric}: average by hour of day",
                               labels={"x": "hour", "y": metric}), width="stretch")
        d = eda["daily_mean"][metric]
        st.plotly_chart(px.line(x=d["dates"], y=d["values"], title=f"{metric}: daily mean",
                                labels={"x": "date", "y": metric}), width="stretch")
        corr = eda["correlation"]
        st.plotly_chart(px.imshow(np.array(corr["values"], dtype=float), x=corr["columns"], y=corr["columns"],
                                  zmin=-1, zmax=1, color_continuous_scale="RdBu_r", title="Correlation"),
                        width="stretch")

# ---------------------------------------------------------- Explainability
with tabs[3]:
    st.subheader("What drives the forecasts (SHAP)")
    shap_df = da.read_artifact_csv("shap_feature_importance.csv")
    if shap_df.empty:
        st.info("SHAP values are created by the training pipeline.")
    else:
        metric = st.selectbox("Metric", sorted(shap_df["metric"].unique()), key="shap_metric")
        part = shap_df[shap_df["metric"] == metric].nlargest(12, "mean_abs_shap")
        st.plotly_chart(px.bar(part.iloc[::-1], x="mean_abs_shap", y="feature", orientation="h",
                               title=f"Mean |SHAP| - {metric} (Random Forest)"), width="stretch")
        for image in sorted((da.artifacts_dir() / "shap_plots").glob(f"*{metric}*.png")):
            st.image(str(image), caption=image.name)
    st.subheader("Explanation of the newest forecast (LIME)")
    lime_df = da.read_artifact_csv("lime_explanations.csv")
    if lime_df.empty:
        st.info("LIME explanations are created by the training pipeline.")
    else:
        metric = st.selectbox("Metric", sorted(lime_df["metric"].unique()), key="lime_metric")
        part = lime_df[lime_df["metric"] == metric]
        st.plotly_chart(px.bar(part.iloc[::-1], x="weight", y="rule", orientation="h",
                               title=f"LIME - {metric} (positive = raises the forecast)"),
                        width="stretch")

# ---------------------------------------------------------- Drift & Models
with tabs[4]:
    st.subheader("Drift events")
    drift = data["drift_log"]
    if drift.empty:
        st.success("No drift event has been logged.")
    else:
        view = drift.sort_values("event_time", ascending=False).copy()
        view["event_time"] = to_local(view["event_time"]).dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(view[["event_time", "metric", "drift_type", "score", "threshold", "action_taken"]],
                     hide_index=True, width="stretch")

    checks = data["drift_checks"]
    if not checks.empty:
        st.subheader("Drift scores")
        kind = st.radio("Type", ["data", "model"], horizontal=True,
                        captions=["PSI (live vs training)", "recent MAE vs limit"])
        part = checks[checks["drift_type"] == kind].copy()
        part["check_time"] = to_local(part["check_time"])
        fig = px.line(part, x="check_time", y="score", color="metric", markers=True)
        if kind == "data":
            fig.add_hline(y=0.25, line_dash="dash", annotation_text="PSI threshold")
        st.plotly_chart(fig, width="stretch")

    st.subheader("Model metrics (validation)")
    comparison = da.read_artifact_csv("model_comparison.csv")
    if comparison.empty:
        st.info("Model metrics are created by the training pipeline.")
    else:
        st.caption("Every model against the naive baseline (the value of 24 hours before).")
        st.dataframe(comparison.round(3), hide_index=True, width="stretch")
        best = da.read_artifact_csv("best_models.csv")
        if not best.empty:
            st.markdown("**Selected model per metric**")
            st.dataframe(best[["metric", "model", "MAE", "RMSE", "R2", "MAE_vs_naive_%", "beats_naive"]].round(3),
                         hide_index=True, width="stretch")

    runs = data["training_runs"]
    if not runs.empty:
        st.subheader("Training runs")
        view = runs.sort_values("started_at", ascending=False).copy()
        view["started_at"] = to_local(view["started_at"]).dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(view[["started_at", "trigger", "request_id", "rows", "duration_seconds", "status"]],
                     hide_index=True, width="stretch")

    ledger = data["ledger"]
    if not ledger.empty:
        st.subheader("Forecast ledger (latest)")
        view = ledger.sort_values("forecast_time", ascending=False).head(60).copy()
        view["forecast_time"] = to_local(view["forecast_time"]).dt.strftime("%m-%d %H:%M")
        view["target_time"] = to_local(view["target_time"]).dt.strftime("%m-%d %H:%M")
        st.dataframe(view[["forecast_time", "target_time", "metric", "forecast", "unit", "model_name", "model_version"]]
                     .round(2), hide_index=True, width="stretch")

# -------------------------------------------------------- Failed Agent Calls
with tabs[5]:
    st.subheader("Fallbacks used (Hopsworks, models, LLM)")
    fb = data.get("fallback_log", pd.DataFrame())
    if fb.empty:
        st.success("No fallback was needed so far.")
    else:
        st.caption("Every time a primary component failed and a fallback took over, "
                   "nothing was lost: the system kept running.")
        summary = fb.groupby(["component", "primary", "fallback"]).size().reset_index(name="times")
        st.dataframe(summary, hide_index=True, width="stretch")
    st.subheader("Failed LLM calls")
    failures = data["llm_failure_log"]
    if failures.empty:
        st.success("No failed LLM call has been logged.")
    else:
        m = st.columns(3)
        m[0].metric("Failed calls", len(failures))
        m[1].metric("Most common error", failures["error_type"].mode().iloc[0])
        m[2].metric("Fallback used", failures["fallback"].mode().iloc[0])
        counts = failures.groupby(["agent", "error_type"]).size().reset_index(name="count")
        st.plotly_chart(px.bar(counts, x="agent", y="count", color="error_type"), width="stretch")
        view = failures.sort_values("failure_time", ascending=False).copy()
        view["failure_time"] = to_local(view["failure_time"]).dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(view[["failure_time", "agent", "error_type", "error", "latency_seconds", "fallback"]],
                     hide_index=True, width="stretch")
        calls = data["agent_call_log"]
        if not calls.empty:
            st.markdown("**Prompt and response of the latest failed calls**")
            bad = calls[calls["status"] == "failed"].sort_values("call_time", ascending=False).head(5)
            for _, row in bad.iterrows():
                with st.expander(f"{row['agent']} - {row['error'][:80]}"):
                    st.text("PROMPT\n" + str(row["prompt"])[:3000])
                    st.text("RESPONSE\n" + str(row["response"])[:2000])