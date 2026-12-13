import numpy as np
import pandas as pd
from scipy import stats


def calculate_summary(data, column):
    valid_values = pd.to_numeric(data[column], errors="coerce").to_numpy(dtype=float)
    valid_values = valid_values[np.isfinite(valid_values)]
    if valid_values.size == 0:
        return {"count": 0, "mean": None, "median": None, "std": None}
    return {
        "count": int(valid_values.size),
        "mean": float(np.mean(valid_values)),
        "median": float(np.median(valid_values)),
        "std": float(np.std(valid_values, ddof=1)) if valid_values.size > 1 else 0.0,
    }


def calculate_confidence_interval(values, confidence=0.95):
    array = np.asarray(values, dtype=float)
    array = array[np.isfinite(array)]
    if array.size < 2:
        return {"error": "At least two valid observations are required."}
    if not 0 < confidence < 1:
        return {"error": "Confidence level must be strictly between 0 and 1."}

    sample_mean = float(np.mean(array))
    if np.std(array, ddof=1) == 0:
        return {
            "mean": sample_mean,
            "lower": sample_mean,
            "upper": sample_mean,
            "count": int(array.size),
        }
    standard_error = float(stats.sem(array))
    degrees_of_freedom = array.size - 1
    lower_limit, upper_limit = stats.t.interval(
        confidence=confidence,
        df=degrees_of_freedom,
        loc=sample_mean,
        scale=standard_error,
    )
    return {
        "mean": sample_mean,
        "lower": float(lower_limit),
        "upper": float(upper_limit),
        "count": int(array.size),
    }


def compare_training_groups(data):
    required_columns = {"training_group", "improvement"}
    if not required_columns.issubset(data.columns):
        return {"error": "Required columns are missing."}

    group_a = pd.to_numeric(
        data.loc[data["training_group"] == "Group A", "improvement"],
        errors="coerce",
    ).to_numpy(dtype=float)
    group_b = pd.to_numeric(
        data.loc[data["training_group"] == "Group B", "improvement"],
        errors="coerce",
    ).to_numpy(dtype=float)
    group_a = group_a[np.isfinite(group_a)]
    group_b = group_b[np.isfinite(group_b)]

    if group_a.size < 2 or group_b.size < 2:
        return {"error": "Both groups require at least two valid observations."}
    if np.std(group_a, ddof=1) == 0 or np.std(group_b, ddof=1) == 0:
        return {"error": "Welch's test is not suitable because a group is constant."}

    test_result = stats.ttest_ind(group_a, group_b, equal_var=False)
    return {
        "group_a_count": int(group_a.size),
        "group_b_count": int(group_b.size),
        "group_a_mean": float(np.mean(group_a)),
        "group_b_mean": float(np.mean(group_b)),
        "mean_difference": float(np.mean(group_a) - np.mean(group_b)),
        "statistic": float(test_result.statistic),
        "p_value": float(test_result.pvalue),
    }
