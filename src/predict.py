import pickle
import numpy as np
import pandas as pd
from LogisticRegression import LogisticRegression


class LogisticPredictor:
    def __init__(self, model_path="logistic_model.pkl"):
        # Load trained model
        with open(model_path, "rb") as f:
            data = pickle.load(f)
        self.model = data['model']
        self.mean = data['mean']
        self.std = data['std']
        self.features = data['features']

    def predict_new_data(self, df_new):
        """
        df_new: Pandas DataFrame containing the feature columns
        Returns: predictions and probabilities
        """
        X_new = df_new[self.features].values
        X_scaled = (X_new - self.mean) / self.std
        y_pred, probs = self.model.predict(X_scaled)
        df_new['Prediction'] = y_pred
        df_new['Probability'] = probs
        print(df_new)
        return df_new, probs
