import streamlit as st
import numpy as np
import pandas as pd
import algo_helpers as ah
import LogisticRegression as lg
import matplotlib.pyplot as plt
import technical_indicators as ti
st.title("📈 NEPSE Indicators + Logistic Regression (Balanced Train/Test)")

file_path = "C:\\CSIT\\Abhi Semester 7\\project\\0 Program\\3_analysis\\classification_2\\final_clean_data.csv"
df = ah.load_and_clean_csv(file_path)

# Sidebar for indicator params
st.sidebar.header("⚙️ Indicator Settings")
ma_period = st.sidebar.number_input("MA Period", 5, 200, 14)
ema_period = st.sidebar.number_input("EMA Period", 5, 200, 14)
rsi_period = st.sidebar.number_input("RSI Period", 5, 200, 14)
macd_short = st.sidebar.number_input("MACD Short EMA", 5, 50, 12)
macd_long = st.sidebar.number_input("MACD Long EMA", 10, 100, 26)
macd_signal = st.sidebar.number_input("MACD Signal", 5, 50, 9)
so_period = st.sidebar.number_input("Stochastic Oscillator Period", 5, 50, 14)
roc_period = st.sidebar.number_input("ROC Period", 5, 50, 12)
vt_period = st.sidebar.number_input("Volatility Period", 5, 50, 14)

# Threshold slider
threshold = st.sidebar.slider("Prediction Threshold", 0.1, 0.9, 0.5)

# Calculate indicators
df["MA"] = ti.sma(df["Close"], ma_period)
df["EMA"] = ti.ema(df["Close"], ema_period)
df["RSI"] = ti.rsi(df["Close"], rsi_period)
df["MACD"], df["Signal"], df["Hist"] = ti.macd(df["Close"], macd_short, macd_long, macd_signal)
# df["SO"] = stochastic_oscillator(df, so_period)
df["ROC"] = ti.roc(df["Close"], roc_period)
df["VT"] = ti.volatility(df["Close"], vt_period)

st.subheader("Processed Data (last 20 rows)")
st.dataframe(df.tail(20))

# -------------------------------
# Prepare logistic regression data
# -------------------------------
train_df = df.dropna(subset=["MA","EMA","RSI","MACD","ROC","VT","outcome"])
X_all = train_df[["MA","EMA","RSI","MACD","ROC","VT"]].values
y_all = train_df["outcome"].astype(str).str.contains("1").astype(int).values

# Manual min-max normalization
X_min = X_all.min(axis=0)
X_max = X_all.max(axis=0)
X_all = (X_all - X_min) / (X_max - X_min + 1e-8)

# Balance dataset
ones_idx = np.where(y_all==1)[0]
zeros_idx = np.where(y_all==0)[0]
min_len = min(len(ones_idx), len(zeros_idx))
balanced_idx = np.concatenate([ones_idx[:min_len], zeros_idx[:min_len]])
X_all = X_all[balanced_idx]
y_all = y_all[balanced_idx]

# Shuffle
shuffle_idx = np.random.permutation(len(X_all))
X_all, y_all = X_all[shuffle_idx], y_all[shuffle_idx]

# Train/test split
split_idx = int(0.7 * len(X_all))
X_train, X_test = X_all[:split_idx], X_all[split_idx:]
y_train, y_test = y_all[:split_idx], y_all[split_idx:]

# Train logistic regression
model = lg.LogisticRegression(lr=0.01, epochs=5000)
model.fit(X_train, y_train)

# Predictions
y_train_pred, _ = model.predict(X_train, threshold)
y_test_pred, _ = model.predict(X_test, threshold)

# Evaluate
train_acc, train_rec, train_prec, train_f1 = model.evaluate(y_train, y_train_pred)
test_acc, test_rec, test_prec, test_f1 = model.evaluate(y_test, y_test_pred)

st.subheader("Logistic Regression Metrics")
st.write("### Training Set")
st.write(f"Accuracy: {train_acc*100:.2f}% | Recall: {train_rec:.4f} | Precision: {train_prec:.4f} | F1: {train_f1:.4f}")
st.write("### Testing Set")
st.write(f"Accuracy: {test_acc*100:.2f}% | Recall: {test_rec:.4f} | Precision: {test_prec:.4f} | F1: {test_f1:.4f}")

# Confusion matrices
cm_train = ah.confusion_matrix(y_train, y_train_pred)
cm_test = ah.confusion_matrix(y_test, y_test_pred)

# st.subheader("Confusion Matrix - Training Set")
# st.write(f"TP: {cm_train['TP']} | FP: {cm_train['FP']}")
# st.write(f"FN: {cm_train['FN']} | TN: {cm_train['TN']}")

st.subheader("Confusion Matrix - Testing Set")
st.write(f"TP: {cm_test['TP']} | FP: {cm_test['FP']}")
st.write(f"FN: {cm_test['FN']} | TN: {cm_test['TN']}")

# Predicted vs actual tables
results_train = pd.DataFrame({"Actual": y_train, "Predicted": y_train_pred})
results_test = pd.DataFrame({"Actual": y_test, "Predicted": y_test_pred})

# st.subheader("Predicted vs Actual")
# st.write("### Training Set (last 20 rows)")
st.dataframe(results_train.tail(20))
st.write("### Testing Set (last 20 rows)")
st.dataframe(results_test.tail(20))

# -------------------------------
# Plots
# -------------------------------
st.subheader("Price with MA & EMA")
fig, ax = plt.subplots(figsize=(10,5))
ax.plot(df["Date"], df["Close"], label="Close", color="black")
ax.plot(df["Date"], df["MA"], label=f"MA({ma_period})", color="blue")
ax.plot(df["Date"], df["EMA"], label=f"EMA({ema_period})", color="red")
ax.legend()
st.pyplot(fig)

st.subheader("📉 MACD")
fig, ax = plt.subplots(figsize=(10,5))
ax.plot(df["Date"], df["MACD"], label="MACD", color="green")
ax.plot(df["Date"], df["Signal"], label="Signal", color="red")
ax.bar(df["Date"], df["Hist"], label="Histogram", color="grey")
ax.legend()
st.pyplot(fig)

st.subheader("📉 RSI")
fig, ax = plt.subplots(figsize=(10,5))
ax.plot(df["Date"], df["RSI"], label="RSI", color="purple")
ax.axhline(70, linestyle="--", color="red")
ax.axhline(30, linestyle="--", color="green")
ax.legend()
st.pyplot(fig)

st.success("✅ Indicators + Balanced Logistic Regression completed with normalization and threshold control.")
