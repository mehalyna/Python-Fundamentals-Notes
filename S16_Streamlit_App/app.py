from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

from analysis import calculate_confidence_interval
from analysis import calculate_summary
from analysis import compare_training_groups


st.set_page_config(page_title="Training Programme Analytics", layout="wide")
st.title("Training Programme Analytics")

DATA_PATH = Path(__file__).resolve().parent / "data" / "training_results.csv"
EXPECTED_COLUMNS = [
    "participant_id",
    "training_group",
    "age",
    "study_hours",
    "pre_test_score",
    "post_test_score",
    "satisfaction_score",
    "improvement",
]


@st.cache_data(show_spinner=False)
def load_training_data(csv_path, modification_time):
    del modification_time
    return pd.read_csv(csv_path)


try:
    if not DATA_PATH.exists():
        st.error("The default dataset is missing.")
        st.stop()

    modification_time = DATA_PATH.stat().st_mtime
    df = load_training_data(DATA_PATH, modification_time)

    missing_columns = [column for column in EXPECTED_COLUMNS if column not in df.columns]
    if missing_columns:
        st.error("The default dataset is missing required columns: " + ", ".join(missing_columns))
        st.stop()

    numeric_columns = [
        "age",
        "study_hours",
        "pre_test_score",
        "post_test_score",
        "satisfaction_score",
        "improvement",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    if df[numeric_columns].isna().any().any():
        st.error("The default dataset contains invalid or missing numerical observations.")
        st.stop()
    if not np.isfinite(df[numeric_columns].to_numpy()).all():
        st.error("The default dataset contains non-finite numerical observations.")
        st.stop()
except (OSError, pd.errors.ParserError) as error:
    st.error("The default dataset could not be loaded: " + str(error))
    st.stop()

st.sidebar.header("Filters")
selected_groups = st.sidebar.multiselect(
    "Training groups",
    options=["Group A", "Group B"],
    default=["Group A", "Group B"],
)
age_minimum = int(df["age"].min())
age_maximum = int(df["age"].max())
age_range = st.sidebar.slider(
    "Age range",
    min_value=age_minimum,
    max_value=age_maximum,
    value=(age_minimum, age_maximum),
)
study_hours_minimum = st.sidebar.slider(
    "Minimum study hours",
    min_value=0.0,
    max_value=float(df["study_hours"].max()),
    value=0.0,
    step=1.0,
)
show_raw_data = st.sidebar.checkbox("Show raw data")

filtered_data = df[
    df["training_group"].isin(selected_groups)
    & df["age"].between(age_range[0], age_range[1])
    & (df["study_hours"] >= study_hours_minimum)
].copy()

if filtered_data.empty:
    st.warning("No observations match the selected filters.")
    st.stop()

participant_count = len(filtered_data)
pre_mean = filtered_data["pre_test_score"].mean()
post_mean = filtered_data["post_test_score"].mean()
improvement_mean = filtered_data["improvement"].mean()

metric_columns = st.columns(4)
metric_columns[0].metric("Participants", participant_count)
metric_columns[1].metric("Mean pre-test", f"{pre_mean:.1f}")
metric_columns[2].metric("Mean post-test", f"{post_mean:.1f}")
metric_columns[3].metric("Mean improvement", f"{improvement_mean:.1f}")

st.subheader("Descriptive analysis")
summary_rows = []
for group_name in ["Group A", "Group B"]:
    group_data = filtered_data[filtered_data["training_group"] == group_name]
    if not group_data.empty:
        summary = calculate_summary(group_data, "improvement")
        summary_rows.append({
            "Training group": group_name,
            "Participant count": summary["count"],
            "Mean improvement": round(summary["mean"], 2),
            "Median improvement": round(summary["median"], 2),
            "Sample standard deviation": round(summary["std"], 2),
        })
group_summary = pd.DataFrame(summary_rows)
st.dataframe(group_summary, use_container_width=True)

st.subheader("Visualisations")
chart_columns = st.columns(3)

fig, ax = plt.subplots(figsize=(5, 3))
ax.hist(filtered_data["improvement"].dropna(), bins=12, edgecolor="black")
ax.set_title("Improvement scores")
ax.set_xlabel("Improvement score")
ax.set_ylabel("Frequency")
chart_columns[0].pyplot(fig)
plt.close(fig)

fig, ax = plt.subplots(figsize=(5, 3))
box_groups = [
    filtered_data.loc[filtered_data["training_group"] == group_name, "improvement"].dropna()
    for group_name in ["Group A", "Group B"]
    if not filtered_data.loc[filtered_data["training_group"] == group_name, "improvement"].dropna().empty
]
box_labels = [
    group_name
    for group_name in ["Group A", "Group B"]
    if not filtered_data.loc[filtered_data["training_group"] == group_name, "improvement"].dropna().empty
]
if box_groups:
    ax.boxplot(box_groups, tick_labels=box_labels)
ax.set_title("Improvement by training group")
ax.set_xlabel("Training group")
ax.set_ylabel("Improvement score")
chart_columns[1].pyplot(fig)
plt.close(fig)

fig, ax = plt.subplots(figsize=(5, 3))
ax.scatter(filtered_data["study_hours"], filtered_data["improvement"], alpha=0.7)
ax.set_title("Study hours and improvement")
ax.set_xlabel("Study hours")
ax.set_ylabel("Improvement score")
chart_columns[2].pyplot(fig)
plt.close(fig)

st.subheader("Statistical analysis")
confidence_level = st.sidebar.slider(
    "Confidence level",
    min_value=0.80,
    max_value=0.99,
    value=0.95,
    step=0.01,
)

confidence_result = calculate_confidence_interval(
    filtered_data["improvement"],
    confidence=confidence_level,
)
if "error" in confidence_result:
    st.info(confidence_result["error"])
else:
    st.write(
        f"The mean improvement is {confidence_result['mean']:.2f}. "
        f"The {confidence_level:.0%} confidence interval is "
        f"{confidence_result['lower']:.2f} to {confidence_result['upper']:.2f} score points."
    )

paired_pre = filtered_data["pre_test_score"].to_numpy(dtype=float)
paired_post = filtered_data["post_test_score"].to_numpy(dtype=float)
paired_finite = np.isfinite(paired_pre) & np.isfinite(paired_post)
paired_pre = paired_pre[paired_finite]
paired_post = paired_post[paired_finite]
if paired_pre.size >= 2:
    paired_result = stats.ttest_rel(paired_post, paired_pre)
    if np.isfinite(paired_result.pvalue):
        st.write(
            f"Paired t-test: mean difference = "
            f"{(paired_post - paired_pre).mean():.2f} score points; "
            f"t = {paired_result.statistic:.2f}; p = {paired_result.pvalue:.4f}."
        )

comparison = compare_training_groups(filtered_data)
if "error" in comparison:
    st.info(comparison["error"])
else:
    st.write(
        f"Welch's t-test: Group A minus Group B mean difference = "
        f"{comparison['mean_difference']:.2f} score points; "
        f"t = {comparison['statistic']:.2f}; p = {comparison['p_value']:.4f}."
    )

correlation_values = filtered_data[
    ["study_hours", "improvement"]
].replace([np.inf, -np.inf], np.nan).dropna()
if len(correlation_values) >= 2:
    correlation_result = stats.pearsonr(
        correlation_values["study_hours"],
        correlation_values["improvement"],
    )
    if np.isfinite(correlation_result.pvalue):
        st.write(
            f"Pearson correlation: r = {correlation_result.statistic:.3f}; "
            f"p = {correlation_result.pvalue:.4f}. "
            "Correlation does not establish causation."
        )

st.subheader("Downloads")
filtered_csv = filtered_data.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered dataset",
    data=filtered_csv,
    file_name="filtered_training_results.csv",
    mime="text/csv",
)
group_csv = group_summary.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download group summary",
    data=group_csv,
    file_name="training_group_summary.csv",
    mime="text/csv",
)

if show_raw_data:
    st.subheader("Filtered raw data")
    st.dataframe(filtered_data, use_container_width=True)
