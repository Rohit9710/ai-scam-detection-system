"""
train_model.py - trains the scam classifier and writes model_artifacts/pipeline.joblib + metrics.json

Model: TF-IDF (word 1-2 grams + character 2-5 grams) -> Logistic Regression or calibrated Linear SVM.
The better one (by 3-fold cross-validated F1 on the training split) is refit and scored ONCE on a
held-out 20% test split. Run from backend/:  python train_model.py
"""
import json, os, warnings
import joblib, pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC
from app.utils import clean_text

warnings.filterwarnings("ignore")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "model_artifacts"); os.makedirs(OUT, exist_ok=True)


def make(clf):
    feats = FeatureUnion([
        ("word", TfidfVectorizer(preprocessor=clean_text, ngram_range=(1, 2), min_df=2, max_features=60000, sublinear_tf=True)),
        ("char", TfidfVectorizer(preprocessor=clean_text, analyzer="char_wb", ngram_range=(2, 5), min_df=3, max_features=60000, sublinear_tf=True)),
    ])
    return Pipeline([("features", feats), ("clf", clf)])


def scores(y, p):
    return {"accuracy": round(accuracy_score(y, p), 4), "precision": round(precision_score(y, p), 4),
            "recall": round(recall_score(y, p), 4), "f1_score": round(f1_score(y, p), 4)}


df = pd.read_csv(os.path.join(BASE, "data", "dataset.csv")).dropna(subset=["text"])
strata = df.label.astype(str) + df.source
Xtr, Xte, ytr, yte, _, ste = train_test_split(df.text, df.label, df.source, test_size=0.2, stratify=strata, random_state=42)

candidates = {
    "logistic_regression": LogisticRegression(C=4, max_iter=2000, class_weight="balanced"),
    "calibrated_linear_svm": CalibratedClassifierCV(LinearSVC(C=0.5, class_weight="balanced"), cv=3),
}
cv = {}
for name, clf in candidates.items():
    cv[name] = float(cross_val_score(make(clf), Xtr, ytr, cv=3, scoring="f1", n_jobs=-1).mean())
    print(f"{name}: CV F1 = {cv[name]:.4f}")
best = max(cv, key=cv.get)
model = make(candidates[best]).fit(Xtr, ytr)
pred = model.predict(Xte)

tn, fp, fn, tp = confusion_matrix(yte, pred).ravel()
per_source = {s: scores(yte[ste == s], pred[(ste == s).values]) for s in ste.unique()}
real = ste.str.startswith("real").values
metrics = {
    "best_model": best, "cv_f1": {k: round(v, 4) for k, v in cv.items()},
    "total_samples": int(len(df)), "train_samples": int(len(Xtr)), "test_samples": int(len(Xte)),
    "samples_by_source": df.source.value_counts().to_dict(),
    "overall": scores(yte, pred), "real_data_only": scores(yte[real], pred[real]),
    "per_source": per_source,
    "confusion_matrix": {"true_negative": int(tn), "false_positive": int(fp), "false_negative": int(fn), "true_positive": int(tp)},
}
joblib.dump(model, os.path.join(OUT, "pipeline.joblib"), compress=3)
json.dump(metrics, open(os.path.join(OUT, "metrics.json"), "w"), indent=2)
print(json.dumps(metrics, indent=2))
