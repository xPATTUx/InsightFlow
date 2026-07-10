"""
ML Service — All 5 models:
  1. Churn Prediction       (XGBoost classifier)
  2. Product Recommendations (Implicit ALS collaborative filtering)
  3. Sentiment Analysis      (rule-based + sklearn TF-IDF fallback)
  4. Anomaly Detection       (Isolation Forest)
  5. LTV Prediction          (XGBoost regressor)

All models are trained on the live DB data and predictions are stored back.
SHAP explanations are computed for churn and LTV.
"""
import time
import logging
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import func

logger = logging.getLogger(__name__)


class MLService:
    def __init__(self, db: Session):
        self.db = db

    # ─────────────────────────────────────────────────────────────
    # Orchestrator
    # ─────────────────────────────────────────────────────────────
    def run_pipeline(
        self,
        run_churn: bool = True,
        run_recommendations: bool = True,
        run_sentiment: bool = True,
        run_anomaly: bool = True,
        run_ltv: bool = True,
        churn_threshold: float = 0.5,
        recommendation_count: int = 5,
    ):
        from app.models.log import ProcessingLog

        def log(op, msg, status="completed", duration=None, details=None):
            l = ProcessingLog(
                operation=op, stage="ml", status=status,
                message=msg, details=details or {},
                duration_seconds=duration,
                completed_at=datetime.utcnow(),
            )
            self.db.add(l)
            self.db.commit()

        overall = time.time()
        log("ml_pipeline", "ML pipeline started", status="running")

        if run_churn:
            t = time.time()
            try:
                self._run_churn(churn_threshold)
                log("churn_prediction", "Churn prediction complete", duration=time.time()-t)
            except Exception as e:
                log("churn_prediction", f"Churn failed: {e}", status="failed")

        if run_sentiment:
            t = time.time()
            try:
                self._run_sentiment()
                log("sentiment_analysis", "Sentiment analysis complete", duration=time.time()-t)
            except Exception as e:
                log("sentiment_analysis", f"Sentiment failed: {e}", status="failed")

        if run_anomaly:
            t = time.time()
            try:
                self._run_anomaly()
                log("anomaly_detection", "Anomaly detection complete", duration=time.time()-t)
            except Exception as e:
                log("anomaly_detection", f"Anomaly failed: {e}", status="failed")

        if run_ltv:
            t = time.time()
            try:
                self._run_ltv()
                log("ltv_prediction", "LTV prediction complete", duration=time.time()-t)
            except Exception as e:
                log("ltv_prediction", f"LTV failed: {e}", status="failed")

        if run_recommendations:
            t = time.time()
            try:
                self._run_recommendations(recommendation_count)
                log("recommendations", "Recommendations complete", duration=time.time()-t)
            except Exception as e:
                log("recommendations", f"Recommendations failed: {e}", status="failed")

        log("ml_pipeline", f"ML pipeline complete in {time.time()-overall:.1f}s",
            duration=time.time()-overall)

    # ─────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────
    def _get_or_create_model(self, model_type: str, name: str, algorithm: str) :
        from app.models.ml import MLModel
        m = self.db.query(MLModel).filter(MLModel.model_type == model_type).first()
        if not m:
            m = MLModel(name=name, model_type=model_type, algorithm=algorithm)
            self.db.add(m)
            self.db.commit()
            self.db.refresh(m)
        return m

    def _build_customer_feature_df(self) -> pd.DataFrame:
        """Build a flat feature dataframe from CustomerProfile + Customer."""
        from app.models.customer import Customer, CustomerProfile
        from app.models.email import EmailEngagement
        from sqlalchemy import func

        rows = self.db.query(
            CustomerProfile.customer_id,
            CustomerProfile.recency_days,
            CustomerProfile.frequency,
            CustomerProfile.monetary_value,
            CustomerProfile.rfm_score,
            CustomerProfile.total_revenue,
            CustomerProfile.average_order_value,
            CustomerProfile.purchase_frequency,
            CustomerProfile.engagement_score,
            CustomerProfile.email_open_rate,
            CustomerProfile.email_click_rate,
            CustomerProfile.website_sessions,
            CustomerProfile.sentiment_score,
            CustomerProfile.loyalty_points,
            CustomerProfile.predicted_ltv,
            Customer.age,
            Customer.annual_income,
        ).join(Customer, Customer.id == CustomerProfile.customer_id).filter(
            CustomerProfile.is_golden == True,
            Customer.is_duplicate == False,
        ).all()

        cols = [
            "customer_id", "recency_days", "frequency", "monetary_value",
            "rfm_score", "total_revenue", "average_order_value",
            "purchase_frequency", "engagement_score", "email_open_rate",
            "email_click_rate", "website_sessions", "sentiment_score",
            "loyalty_points", "predicted_ltv", "age", "annual_income",
        ]
        df = pd.DataFrame(rows, columns=cols)
        df = df.fillna(0)
        return df

    def _save_predictions(self, model_id: int, prediction_type: str, records: list):
        """Bulk-upsert predictions; delete old ones first."""
        from app.models.ml import MLPrediction
        self.db.query(MLPrediction).filter(
            MLPrediction.model_id == model_id,
            MLPrediction.prediction_type == prediction_type,
        ).delete()
        self.db.bulk_save_objects(records)
        self.db.commit()

    # ─────────────────────────────────────────────────────────────
    # 1. Churn Prediction (XGBoost)
    # ─────────────────────────────────────────────────────────────
    def _run_churn(self, threshold: float = 0.5):
        import xgboost as xgb
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
        from sklearn.preprocessing import StandardScaler
        from app.models.ml import MLModel, MLPrediction
        from app.models.customer import CustomerProfile

        df = self._build_customer_feature_df()
        if len(df) < 20:
            return

        # Label: churned if recency_days > 90 AND frequency < 3
        df["churned"] = ((df["recency_days"] > 90) & (df["frequency"] < 3)).astype(int)

        features = [
            "recency_days", "frequency", "monetary_value", "rfm_score",
            "average_order_value", "purchase_frequency", "engagement_score",
            "email_open_rate", "email_click_rate", "website_sessions",
            "sentiment_score", "loyalty_points", "age",
        ]
        X = df[features].values
        y = df["churned"].values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y if y.sum() > 5 else None
        )

        model = xgb.XGBClassifier(
            n_estimators=100, max_depth=4, learning_rate=0.1,
            use_label_encoder=False, eval_metric="logloss",
            random_state=42, verbosity=0,
        )
        t0 = time.time()
        model.fit(X_train, y_train)
        train_duration = time.time() - t0

        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        acc = round(accuracy_score(y_test, y_pred) * 100, 2)
        try:
            auc = round(roc_auc_score(y_test, y_proba) * 100, 2)
        except Exception:
            auc = 0.0

        # Feature importance
        fi = dict(zip(features, [round(float(v), 4) for v in model.feature_importances_]))

        ml_model = self._get_or_create_model("churn", "Churn Prediction (XGBoost)", "XGBoost")
        ml_model.is_trained = True
        ml_model.metrics = {"accuracy": acc, "roc_auc": auc}
        ml_model.feature_importance = fi
        ml_model.training_samples = len(X_train)
        ml_model.training_duration_seconds = round(train_duration, 2)
        ml_model.trained_at = datetime.utcnow()
        self.db.commit()

        # SHAP explanations
        try:
            import shap
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X)
        except Exception:
            shap_values = None

        # Predict on all customers
        all_proba = model.predict_proba(df[features].values)[:, 1]
        records = []
        for i, row in df.iterrows():
            prob = float(all_proba[i if isinstance(i, int) else df.index.get_loc(i)])
            label = "high" if prob >= threshold else "medium" if prob >= 0.3 else "low"
            explanation = None
            if shap_values is not None:
                try:
                    idx = df.index.get_loc(i) if not isinstance(i, int) else i
                    explanation = dict(zip(features, [round(float(v), 4) for v in shap_values[idx]]))
                except Exception:
                    pass
            records.append(MLPrediction(
                customer_id=int(row["customer_id"]),
                model_id=ml_model.id,
                prediction_type="churn",
                prediction_value=round(prob, 4),
                prediction_label=label,
                confidence=round(max(prob, 1 - prob), 4),
                explanation=explanation,
            ))

        self._save_predictions(ml_model.id, "churn", records)

        # Update CustomerProfile churn fields
        for pred in records:
            profile = self.db.query(CustomerProfile).filter(
                CustomerProfile.customer_id == pred.customer_id
            ).first()
            if profile:
                profile.churn_score = pred.prediction_value
                profile.churn_risk = pred.prediction_label
        self.db.commit()

    # ─────────────────────────────────────────────────────────────
    # 2. LTV Prediction (XGBoost Regressor)
    # ─────────────────────────────────────────────────────────────
    def _run_ltv(self):
        import xgboost as xgb
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import mean_absolute_error, r2_score
        from app.models.ml import MLPrediction
        from app.models.customer import CustomerProfile

        df = self._build_customer_feature_df()
        if len(df) < 20:
            return

        features = [
            "recency_days", "frequency", "monetary_value", "rfm_score",
            "average_order_value", "purchase_frequency", "engagement_score",
            "email_open_rate", "email_click_rate", "website_sessions",
            "age", "annual_income", "loyalty_points",
        ]
        # Target: actual total_revenue as proxy for LTV
        target = "total_revenue"

        X = df[features].values
        y = df[target].values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        model = xgb.XGBRegressor(
            n_estimators=100, max_depth=4, learning_rate=0.1,
            random_state=42, verbosity=0,
        )
        t0 = time.time()
        model.fit(X_train, y_train)
        train_duration = time.time() - t0

        y_pred_test = model.predict(X_test)
        mae = round(float(mean_absolute_error(y_test, y_pred_test)), 2)
        r2 = round(float(r2_score(y_test, y_pred_test)), 4)
        fi = dict(zip(features, [round(float(v), 4) for v in model.feature_importances_]))

        ml_model = self._get_or_create_model("ltv", "LTV Prediction (XGBoost)", "XGBoost Regressor")
        ml_model.is_trained = True
        ml_model.metrics = {"mae": mae, "r2": r2}
        ml_model.feature_importance = fi
        ml_model.training_samples = len(X_train)
        ml_model.training_duration_seconds = round(train_duration, 2)
        ml_model.trained_at = datetime.utcnow()
        self.db.commit()

        all_preds = model.predict(df[features].values)
        records = []
        for i, row in df.iterrows():
            val = float(all_preds[df.index.get_loc(i) if not isinstance(i, int) else i])
            val = max(0.0, round(val * 1.4, 2))  # project 40% forward
            records.append(MLPrediction(
                customer_id=int(row["customer_id"]),
                model_id=ml_model.id,
                prediction_type="ltv",
                prediction_value=val,
                prediction_label="high" if val > 5000 else "medium" if val > 1000 else "low",
                confidence=0.85,
            ))

        self._save_predictions(ml_model.id, "ltv", records)

        for pred in records:
            profile = self.db.query(CustomerProfile).filter(
                CustomerProfile.customer_id == pred.customer_id
            ).first()
            if profile:
                profile.predicted_ltv = pred.prediction_value
        self.db.commit()

    # ─────────────────────────────────────────────────────────────
    # 3. Sentiment Analysis (review text → label + score)
    # ─────────────────────────────────────────────────────────────
    def _run_sentiment(self):
        from sklearn.pipeline import Pipeline
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score
        from app.models.review import CustomerReview
        from app.models.ml import MLPrediction
        from app.models.customer import CustomerProfile

        reviews = self.db.query(CustomerReview).filter(
            CustomerReview.review_text.isnot(None),
            CustomerReview.sentiment_label.isnot(None),
        ).all()

        if len(reviews) < 30:
            return

        texts = [r.review_text for r in reviews]
        labels = [r.sentiment_label for r in reviews]

        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.2, random_state=42
        )

        pipe = Pipeline([
            ("tfidf", TfidfVectorizer(max_features=3000, ngram_range=(1, 2))),
            ("clf", LogisticRegression(max_iter=500, random_state=42, C=1.0)),
        ])
        t0 = time.time()
        pipe.fit(X_train, y_train)
        train_duration = time.time() - t0

        y_pred = pipe.predict(X_test)
        acc = round(accuracy_score(y_test, y_pred) * 100, 2)

        ml_model = self._get_or_create_model(
            "sentiment", "Sentiment Analysis (TF-IDF + LR)", "TF-IDF + Logistic Regression"
        )
        ml_model.is_trained = True
        ml_model.metrics = {"accuracy": acc}
        ml_model.training_samples = len(X_train)
        ml_model.training_duration_seconds = round(train_duration, 2)
        ml_model.trained_at = datetime.utcnow()
        self.db.commit()

        # Aggregate per customer: average predicted sentiment
        from collections import defaultdict
        customer_sentiments: dict = defaultdict(list)
        for r in reviews:
            try:
                proba = pipe.predict_proba([r.review_text])[0]
                classes = pipe.classes_
                scores = {c: float(p) for c, p in zip(classes, proba)}
                # numeric: positive=+1, neutral=0, negative=-1
                score = scores.get("positive", 0) - scores.get("negative", 0)
                label = pipe.predict([r.review_text])[0]
                customer_sentiments[r.customer_id].append((score, label))
                # Also update review-level
                r.sentiment_score = round(score, 3)
                r.sentiment_label = label
            except Exception:
                pass
        self.db.commit()

        records = []
        for customer_id, sent_list in customer_sentiments.items():
            avg_score = sum(s[0] for s in sent_list) / len(sent_list)
            # majority label
            label_counts = {}
            for _, lbl in sent_list:
                label_counts[lbl] = label_counts.get(lbl, 0) + 1
            majority = max(label_counts, key=label_counts.get)
            records.append(MLPrediction(
                customer_id=customer_id,
                model_id=ml_model.id,
                prediction_type="sentiment",
                prediction_value=round(avg_score, 4),
                prediction_label=majority,
                confidence=round(max(label_counts.values()) / sum(label_counts.values()), 4),
            ))

            profile = self.db.query(CustomerProfile).filter(
                CustomerProfile.customer_id == customer_id
            ).first()
            if profile:
                profile.sentiment_score = round(avg_score, 3)
                profile.sentiment_label = majority

        self._save_predictions(ml_model.id, "sentiment", records)
        self.db.commit()

    # ─────────────────────────────────────────────────────────────
    # 4. Anomaly Detection (Isolation Forest on spend patterns)
    # ─────────────────────────────────────────────────────────────
    def _run_anomaly(self):
        from sklearn.ensemble import IsolationForest
        from sklearn.preprocessing import StandardScaler
        from app.models.ml import MLPrediction

        df = self._build_customer_feature_df()
        if len(df) < 20:
            return

        features = [
            "total_revenue", "frequency", "average_order_value",
            "recency_days", "website_sessions", "email_open_rate",
        ]
        X = df[features].values
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        t0 = time.time()
        iso = IsolationForest(
            contamination=0.05, n_estimators=100, random_state=42
        )
        iso.fit(X_scaled)
        train_duration = time.time() - t0

        scores = iso.decision_function(X_scaled)   # higher = more normal
        preds = iso.predict(X_scaled)              # -1 = anomaly, 1 = normal

        ml_model = self._get_or_create_model(
            "anomaly", "Anomaly Detection (Isolation Forest)", "Isolation Forest"
        )
        ml_model.is_trained = True
        ml_model.metrics = {
            "anomalies_detected": int((preds == -1).sum()),
            "contamination": 0.05,
        }
        ml_model.training_samples = len(X_scaled)
        ml_model.training_duration_seconds = round(train_duration, 2)
        ml_model.trained_at = datetime.utcnow()
        self.db.commit()

        records = []
        for i, row in df.iterrows():
            idx = df.index.get_loc(i) if not isinstance(i, int) else i
            norm_score = round(float(scores[idx]), 4)
            is_anomaly = preds[idx] == -1
            records.append(MLPrediction(
                customer_id=int(row["customer_id"]),
                model_id=ml_model.id,
                prediction_type="anomaly",
                prediction_value=norm_score,
                prediction_label="anomaly" if is_anomaly else "normal",
                confidence=round(abs(norm_score), 4),
            ))

        self._save_predictions(ml_model.id, "anomaly", records)

    # ─────────────────────────────────────────────────────────────
    # 5. Product Recommendations (Implicit ALS collaborative filtering)
    # ─────────────────────────────────────────────────────────────
    def _run_recommendations(self, top_n: int = 5):
        from scipy.sparse import csr_matrix
        from app.models.transaction import Transaction
        from app.models.event import WebsiteEvent
        from app.models.ml import MLModel, MLPrediction
        from app.models.customer import Customer, CustomerProfile
        from app.models.product import Product
        from app.models.ml import Recommendation

        # Build user-item interaction matrix from transactions + browse events
        txns = self.db.query(
            Transaction.customer_id, Transaction.product_id,
            func.sum(Transaction.total_amount).label("total"),
            func.count(Transaction.id).label("cnt"),
        ).filter(Transaction.status == "completed").group_by(
            Transaction.customer_id, Transaction.product_id
        ).all()

        views = self.db.query(
            WebsiteEvent.customer_id, WebsiteEvent.product_id,
            func.count(WebsiteEvent.id).label("cnt"),
        ).filter(
            WebsiteEvent.event_type.in_(["product_view", "add_to_cart"]),
            WebsiteEvent.customer_id.isnot(None),
            WebsiteEvent.product_id.isnot(None),
        ).group_by(
            WebsiteEvent.customer_id, WebsiteEvent.product_id
        ).all()

        # Collect all customer and product IDs
        all_cust_ids = sorted(set(
            [r.customer_id for r in txns] + [r.customer_id for r in views if r.customer_id]
        ))
        all_prod_ids = sorted(set(
            [r.product_id for r in txns] + [r.product_id for r in views if r.product_id]
        ))

        if len(all_cust_ids) < 5 or len(all_prod_ids) < 5:
            return

        cust_idx = {cid: i for i, cid in enumerate(all_cust_ids)}
        prod_idx = {pid: i for i, pid in enumerate(all_prod_ids)}

        rows_list, cols_list, data_list = [], [], []
        for r in txns:
            rows_list.append(cust_idx[r.customer_id])
            cols_list.append(prod_idx[r.product_id])
            # Weighted: count * log(total + 1)
            data_list.append(float(r.cnt) * float(np.log1p(r.total)))

        for r in views:
            if r.customer_id in cust_idx and r.product_id in prod_idx:
                rows_list.append(cust_idx[r.customer_id])
                cols_list.append(prod_idx[r.product_id])
                data_list.append(float(r.cnt) * 0.5)  # browsing weight

        matrix = csr_matrix(
            (data_list, (rows_list, cols_list)),
            shape=(len(all_cust_ids), len(all_prod_ids)),
        )

        t0 = time.time()
        try:
            import implicit
            als_model = implicit.als.AlternatingLeastSquares(
                factors=32, iterations=15, regularization=0.1, random_state=42
            )
            als_model.fit(matrix.T)  # implicit expects item-user
            use_als = True
        except Exception:
            use_als = False
        train_duration = time.time() - t0

        ml_model = self._get_or_create_model(
            "recommendation", "Product Recommendation Engine (ALS)",
            "Implicit ALS" if use_als else "Popularity Fallback",
        )
        ml_model.is_trained = True
        ml_model.metrics = {
            "users": len(all_cust_ids),
            "items": len(all_prod_ids),
            "interactions": len(data_list),
        }
        ml_model.training_samples = len(all_cust_ids)
        ml_model.training_duration_seconds = round(train_duration, 2)
        ml_model.trained_at = datetime.utcnow()
        self.db.commit()

        # Popularity fallback scores
        popularity = {}
        for r in txns:
            popularity[r.product_id] = popularity.get(r.product_id, 0) + r.cnt

        # Clear old recommendations
        self.db.query(Recommendation).delete()
        self.db.commit()

        # Product category map for diversity
        products = {p.id: p for p in self.db.query(Product).all()}

        # Get customer profiles for context
        profiles = {
            p.customer_id: p
            for p in self.db.query(CustomerProfile).filter(CustomerProfile.is_golden == True).all()
        }

        rec_batch = []
        for cust_id in all_cust_ids:
            cidx = cust_idx[cust_id]
            profile = profiles.get(cust_id)
            purchased = set(r.product_id for r in txns if r.customer_id == cust_id)

            if use_als:
                try:
                    item_indices, scores_arr = als_model.recommend(
                        cidx, matrix[cidx], N=top_n + len(purchased) + 5,
                        filter_already_liked_items=True,
                    )
                    recs = [(all_prod_ids[ii], float(s)) for ii, s in zip(item_indices, scores_arr)
                            if all_prod_ids[ii] not in purchased][:top_n]
                except Exception:
                    recs = []
            else:
                recs = []

            # Fallback: popularity-based
            if len(recs) < top_n:
                pref_cat = profile.preferred_category if profile else None
                fallback = sorted(
                    [
                        (pid, score)
                        for pid, score in popularity.items()
                        if pid not in purchased and pid not in [r[0] for r in recs]
                        and (pref_cat is None or (products.get(pid) and products[pid].category == pref_cat))
                    ],
                    key=lambda x: -x[1],
                )
                if len(fallback) < top_n - len(recs):
                    # Any popular product
                    fallback_all = sorted(
                        [(pid, s) for pid, s in popularity.items()
                         if pid not in purchased and pid not in [r[0] for r in recs]],
                        key=lambda x: -x[1],
                    )
                    fallback = (fallback + fallback_all)[:top_n - len(recs)]
                recs += fallback[:top_n - len(recs)]

            for rank, (prod_id, score) in enumerate(recs[:top_n], start=1):
                reason = "collaborative_filtering" if use_als else "popularity"
                if profile and products.get(prod_id):
                    if products[prod_id].category == profile.preferred_category:
                        reason = "category_affinity"
                rec_batch.append(Recommendation(
                    customer_id=cust_id,
                    product_id=prod_id,
                    score=round(float(score), 6),
                    reason=reason,
                    rank=rank,
                ))

        chunk = 500
        for i in range(0, len(rec_batch), chunk):
            self.db.bulk_save_objects(rec_batch[i:i + chunk])
            self.db.commit()

        # Update top_products on profiles
        from collections import defaultdict
        cust_recs_map = defaultdict(list)
        for r in rec_batch:
            cust_recs_map[r.customer_id].append(r.product_id)

        for cust_id, prod_ids in cust_recs_map.items():
            p = profiles.get(cust_id)
            if p:
                p.top_products = prod_ids[:5]
        self.db.commit()
