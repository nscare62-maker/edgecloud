"""
Cloud ML Processing Core - Tier 3 Isolation Forest Anomaly Detector
Leverages scikit-learn Isolation Forest for unsupervised multi-variable pattern analysis.
Detects subtle covariance distortions and multi-dimensional correlations that bypass
individual Tier 1 thresholds and Tier 2 single-variable statistical tests.
"""

import time
import numpy as np
from typing import Dict, Any, List, Tuple

try:
    from sklearn.ensemble import IsolationForest
except Exception:
    class PureNumpyIsolationTree:
        def __init__(self, max_height):
            self.max_height = max_height
            self.split_feat = None
            self.split_val = None
            self.left = None
            self.right = None
            self.size = 0

        def fit(self, X, current_height=0):
            n = len(X)
            self.size = n
            if current_height >= self.max_height or n <= 1:
                return self
            n_features = X.shape[1]
            feat = int(np.random.randint(0, n_features))
            min_val = float(X[:, feat].min())
            max_val = float(X[:, feat].max())
            if min_val >= max_val:
                return self
            split = float(np.random.uniform(min_val, max_val))
            left_mask = X[:, feat] < split
            if left_mask.sum() == 0 or left_mask.sum() == n:
                return self
            self.split_feat = feat
            self.split_val = split
            self.left = PureNumpyIsolationTree(self.max_height).fit(X[left_mask], current_height + 1)
            self.right = PureNumpyIsolationTree(self.max_height).fit(X[~left_mask], current_height + 1)
            return self

        def path_length(self, x, current_depth=0):
            if self.left is None or self.right is None:
                n = self.size
                if n <= 1:
                    return current_depth
                if n == 2:
                    return current_depth + 1.0
                return current_depth + (2.0 * (np.log(n - 1) + 0.5772156649) - (2.0 * (n - 1) / n))
            if x[self.split_feat] < self.split_val:
                return self.left.path_length(x, current_depth + 1)
            else:
                return self.right.path_length(x, current_depth + 1)

    class PureNumpyIsolationForest:
        def __init__(self, n_estimators=100, contamination=0.05, random_state=42, n_jobs=1):
            self.n_estimators = n_estimators
            self.contamination = contamination
            self.random_state = random_state
            self.trees = []
            self.subsample_size = 256
            self.offset_ = -0.5

        def fit(self, X):
            if self.random_state is not None:
                np.random.seed(self.random_state)
            n = len(X)
            self.subsample_size = min(256, n)
            max_height = int(np.ceil(np.log2(max(self.subsample_size, 2))))
            self.trees = []
            for _ in range(self.n_estimators):
                idx = np.random.choice(n, size=self.subsample_size, replace=False)
                tree = PureNumpyIsolationTree(max_height).fit(X[idx])
                self.trees.append(tree)
            scores = self._score_samples(X)
            self.offset_ = float(np.percentile(scores, 100.0 * self.contamination))
            return self

        def _c(self, n):
            if n <= 1:
                return 1.0
            if n == 2:
                return 1.0
            return 2.0 * (np.log(n - 1) + 0.5772156649) - (2.0 * (n - 1) / n)

        def _score_samples(self, X):
            c = self._c(self.subsample_size)
            scores = []
            for row in X:
                avg_path = np.mean([t.path_length(row) for t in self.trees])
                s = -(2.0 ** (-avg_path / c))
                scores.append(s)
            return np.array(scores)

        def decision_function(self, X):
            return self._score_samples(X) - self.offset_

        def predict(self, X):
            df = self.decision_function(X)
            return np.where(df < 0, -1, 1)

    IsolationForest = PureNumpyIsolationForest

class CloudMLEngine:
    def __init__(self, contamination: float = 0.05, n_estimators: int = 100):
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.model: IsolationForest = IsolationForest(
            n_estimators=n_estimators,
            contamination=contamination,
            random_state=42,
            n_jobs=1
        )
        self.is_fitted: bool = False
        self.training_samples_count: int = 0
        self.training_time_sec: float = 0.0
        self.model_version: str = "v2.1-isolation-forest"
        
        # Pre-train on industrial baseline dataset
        self._bootstrap_model()

    def _extract_features(self, sample: Dict[str, Any]) -> np.ndarray:
        """
        Engineers multi-dimensional feature vector:
        1. Temperature (°C)
        2. Humidity (%RH)
        3. Pressure (kPa)
        4. Vibration (g RMS)
        5. Thermal-Moisture Psychrometric Proxy (temp / max(1.0, hum))
        6. Mechanical-Pneumatic Coupling (press * vib)
        """
        temp = float(sample.get("temperature", 26.5))
        hum = float(sample.get("humidity", 48.0))
        press = float(sample.get("pressure", 101.3))
        vib = float(sample.get("vibration", 0.28))
        
        feat_psychro = temp / max(1.0, hum)
        feat_coupling = press * vib
        
        return np.array([temp, hum, press, vib, feat_psychro, feat_coupling], dtype=np.float32)

    def _bootstrap_model(self):
        """Generates synthetic nominal industrial data and fits the baseline model."""
        start_t = time.perf_counter()
        np.random.seed(42)
        n_samples = 1500
        
        # Nominal temperature: 24 - 28°C
        t = np.linspace(0, 50, n_samples)
        temp = 26.5 + 1.2 * np.sin(t * 0.1) + np.random.normal(0, 0.25, n_samples)
        hum = 48.0 - 0.8 * np.sin(t * 0.1) + np.random.normal(0, 0.45, n_samples)
        press = 101.32 + 0.4 * np.sin(t * 0.4) + np.random.normal(0, 0.15, n_samples)
        vib = 0.28 + 0.05 * np.sin(t * 1.5) + np.abs(np.random.normal(0, 0.04, n_samples))
        
        X_nominal = []
        for i in range(n_samples):
            s = {"temperature": temp[i], "humidity": hum[i], "pressure": press[i], "vibration": vib[i]}
            X_nominal.append(self._extract_features(s))
            
        X = np.array(X_nominal)
        self.model.fit(X)
        self.is_fitted = True
        self.training_samples_count = n_samples
        self.training_time_sec = round(time.perf_counter() - start_t, 3)
        print(f"[CLOUD ML] Tier 3 Isolation Forest bootstrapped with {n_samples} samples in {self.training_time_sec}s")

    def infer(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        """
        Tier 3: Machine Learning Inference (Execution time: ~20-60 ms).
        Returns anomaly decision, normalized score (0.0 to 1.0), and feature contributions.
        """
        start_t = time.perf_counter()
        
        features = self._extract_features(sample).reshape(1, -1)
        
        # decision_function: lower values indicate abnormal points
        # Typical range is approximately [-0.5, 0.2]
        raw_score = float(self.model.decision_function(features)[0])
        pred = int(self.model.predict(features)[0])  # -1 for anomaly, +1 for nominal
        
        # Map raw decision function to [0.0, 1.0] anomaly confidence
        # Where 1.0 is extremely anomalous, and 0.0 is completely nominal
        # A raw_score <= 0.0 typically triggers the model's contamination cutoff
        normalized_score = float(np.clip(1.0 / (1.0 + np.exp(raw_score * 12.0)), 0.0, 1.0))
        
        is_anomaly = (pred == -1) or (normalized_score > 0.60)
        
        elapsed_ms = (time.perf_counter() - start_t) * 1000.0
        
        reason = None
        if is_anomaly:
            reason = (
                f"MULTIVARIATE CORRELATION ANOMALY: Isolation Forest identified complex covariance breach "
                f"(Anomaly Score: {normalized_score:.2f}, Decision Metric: {raw_score:.3f})"
            )

        return {
            "tier": 3,
            "name": "Cloud Isolation Forest ML",
            "triggered": is_anomaly,
            "anomaly_score": round(normalized_score, 3),
            "raw_decision_score": round(raw_score, 4),
            "model_version": self.model_version,
            "reason": reason,
            "execution_ms": round(elapsed_ms, 2)
        }

    def retrain(self, custom_samples: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Online retraining endpoint for continuous domain adaptation."""
        if len(custom_samples) < 50:
            return {"status": "error", "message": "Minimum 50 samples required for retraining."}
            
        start_t = time.perf_counter()
        X = np.array([self._extract_features(s) for s in custom_samples])
        self.model.fit(X)
        self.training_samples_count = len(custom_samples)
        self.training_time_sec = round(time.perf_counter() - start_t, 3)
        return {
            "status": "success",
            "samples_fitted": self.training_samples_count,
            "training_time_sec": self.training_time_sec,
            "model_version": self.model_version
        }

