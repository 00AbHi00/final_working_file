import pickle
import numpy as np

# Load
with open("logistic_model.pkl", "rb") as f:
    data = pickle.load(f)

model = data['model']
mean = data['mean']
std = data['std']
features = data['features']

# Example: new sample
X_new = np.array([[700, 710, 50, 1, 650, 40]])  # values for SMA, EMA, RSI, MACD, ROC, VOL

# Scale features
X_scaled = (X_new - mean) / std

# Predict
y_pred, probs = model.predict(X_scaled)
print("Predicted class:", y_pred)
print("Probability:", probs)
