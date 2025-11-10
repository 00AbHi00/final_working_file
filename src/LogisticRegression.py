import numpy as np
class LogisticRegression:
    def __init__(self, lr=0.01, epochs=1000):
        self.lr = lr
        self.epochs = epochs
        self.W = None
        self.b = 0

    def sigmoid(self, z):
        # Prevent overflow by clipping z
        z = np.clip(z, -500, 500)
        return 1 / (1 + np.exp(-z))

  
    def fit(self, X, y):
        m, n = X.shape
        self.W = np.zeros(n)
        self.b = 0
        for _ in range(self.epochs):
            linear = np.dot(X, self.W) + self.b
            y_pred = self.sigmoid(linear)
            dw = (1/m) * np.dot(X.T, (y_pred - y))
            db = (1/m) * np.sum(y_pred - y)
            self.W -= self.lr * dw
            self.b -= self.lr * db

    def predict(self, X, threshold=0.5):
        # threshold=0.4
        linear = np.dot(X, self.W) + self.b
        probs = self.sigmoid(linear)
        return (probs >= threshold).astype(int), probs

    def evaluate(self, y_true, y_pred):
        TP = np.sum((y_true == 1) & (y_pred == 1))
        TN = np.sum((y_true == 0) & (y_pred == 0))
        FP = np.sum((y_true == 0) & (y_pred == 1))
        FN = np.sum((y_true == 1) & (y_pred == 0))
        accuracy = (TP + TN) / (TP + TN + FP + FN)
        recall = TP / (TP + FN) if (TP + FN) > 0 else 0
        precision = TP / (TP + FP) if (TP + FP) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        return TP,TN,FP,FN, accuracy, recall, precision, f1
