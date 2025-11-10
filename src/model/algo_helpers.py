import numpy as np
import pandas as pd
# -------------------------------
# Confusion Matrix
# -------------------------------
def confusion_matrix(y_true, y_pred):
    TP = np.sum((y_true == 1) & (y_pred == 1))
    TN = np.sum((y_true == 0) & (y_pred == 0))
    FP = np.sum((y_true == 0) & (y_pred == 1))
    FN = np.sum((y_true == 1) & (y_pred == 0))
    return {"TP": TP, "TN": TN, "FP": FP, "FN": FN}


# -------------------------------
# Load and clean CSV
# -------------------------------
def load_and_clean_csv(path):
    df = pd.read_csv(path)
    numeric_cols = ["numTrans", "tradedShares", "amount", "Close", "Change", "Percentage change"]
    for col in numeric_cols:
        df[col] = df[col].astype(str).str.replace(",", "", regex=True)
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df.dropna(subset=numeric_cols, inplace=True)
    return df

