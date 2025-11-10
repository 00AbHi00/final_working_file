import numpy as np
import pandas as pd
import pickle
from LogisticRegression import LogisticRegression
from model.technical_indicators import sma, ema, rsi, macd, roc, volume_trading

# -------------------------------
# Load and clean CSV
# -------------------------------
def load_and_clean_csv(path):
    df = pd.read_csv(path, low_memory=False)
    numeric_cols = ["numTrans", "tradedShares", "amount", "Close", "Change"]
    for col in numeric_cols:
        df[col] = df[col].astype(str).str.replace(",", "", regex=True)
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df.dropna(subset=numeric_cols, inplace=True)
    df.sort_values("date", inplace=True)
    return df

# -------------------------------
# Train Logistic Regression Model
# -------------------------------
def train_model(csv_path, lr=0.01, epochs=1000, threshold=0.5, model_output="logistic_model.pkl"):
    print("📂 Loading and preparing data...")
    df = load_and_clean_csv(csv_path)
    
    # Compute technical indicators
    print("⚙️ Computing technical indicators...")
    df["SMA"] = sma(df["Close"], 14)
    df["EMA"] = ema(df["Close"], 14)
    df["RSI"] = rsi(df["Close"], 14)
    macd_line, signal_line, hist = macd(df["Close"])
    df["MACD"] = macd_line
    df["ROC"] = roc(df["Close"], 10)
    df["VOL"] = volume_trading(df["Close"], 10)

    # Drop rows with missing or infinite values
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    df.dropna(subset=["SMA", "EMA", "RSI", "MACD", "ROC", "VOL", "Outcome"], inplace=True)

    # Prepare features and target
    X = df[["SMA", "EMA", "RSI", "MACD", "ROC", "VOL"]].values
    y = df["Outcome"].astype(int).values

    # Split data (70% train / 30% test)
    split_idx = int(0.7* len(X))
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    # Normalize features
    X_mean = X_train.mean(axis=0)
    X_std = X_train.std(axis=0) + 1e-9
    X_train = (X_train - X_mean) / X_std
    X_test = (X_test - X_mean) / X_std

    print("🚀 Training Logistic Regression model...")
    model = LogisticRegression(lr=lr, epochs=epochs)
    model.fit(X_train, y_train)

    # Predictions
    y_train_pred, _ = model.predict(X_train, threshold)
    y_test_pred, _ = model.predict(X_test, threshold)

    # Evaluate
    # TP1,TN1,FP1,FN1, train_acc, train_rec, train_prec, train_f1 = model.evaluate(y_train, y_train_pred)
    TP2,TN2,FP2,FN2, test_acc, test_rec, test_prec, test_f1 = model.evaluate(y_test, y_test_pred)



    # print("\n✅ Training Complete!")
    # print("training: True", TP1,TN1)
    # print("training: False", FP1,FN1)
    # print(f"Train -> Acc: {train_acc:.3f}, Prec: {train_prec:.3f}, Rec: {train_rec:.3f}, F1: {train_f1:.3f}")
    
    
    # print("testing: True", TP2,TN2)
    # print("testing: False", FP2,FN2)
    # print(f"Test  -> Acc: {test_acc:.3f}, Prec: {test_prec:.3f}, Rec: {test_rec:.3f}, F1: {test_f1:.3f}")

    # Save model and normalization info
    with open(model_output, "wb") as f:
        pickle.dump({
            "model": model,
            "mean": X_mean,
            "std": X_std,
            "features": ["SMA", "EMA", "RSI", "MACD", "ROC", "VOL"]
        }, f)

    print(f"\n💾 Model saved successfully as '{model_output}'")


def load_model(model_path="model/logistic_model.pkl"):
    with open(model_path, "rb") as f:
        data = pickle.load(f)
    model = data['model']
    mean = data['mean']
    std = data['std']
    features = data['features']
    return model, mean, std, features





# -------------------------------
# Main
# -------------------------------
if __name__ == "__main__":
    csv_path = "model/final_clean_data.csv"  
    train_model(csv_path)

