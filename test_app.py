import pytest
import io
import pandas as pd
from fastapi.testclient import TestClient
from app import app, feature_engineering, model, scaler, encoder

client = TestClient(app)

def test_ml_artifacts_loaded():
    """Verify all 3 pickle artifacts are correctly loaded."""
    assert model is not None, "Model failed to load"
    assert scaler is not None, "Scaler failed to load"
    assert encoder is not None, "Encoder failed to load"
    assert len(encoder) == 37, f"Expected 37 features, got {len(encoder)}"
    assert list(scaler.feature_names_in_) == list(encoder), "Scaler features mismatch encoder list"

def test_feature_engineering_structure():
    """Verify feature engineering produces exact 37-column ordered DataFrame."""
    sample_input = {
        "gender": "Female",
        "senior_citizen": 0,
        "partner": "No",
        "dependents": "No",
        "tenure": 2,
        "phone_service": "Yes",
        "multiple_lines": "No",
        "internet_service": "Fiber optic",
        "online_security": "No",
        "online_backup": "No",
        "device_protection": "No",
        "tech_support": "No",
        "streaming_tv": "Yes",
        "streaming_movies": "Yes",
        "contract": "Month-to-month",
        "paperless_billing": "Yes",
        "payment_method": "Electronic check",
        "monthly_charges": 89.85,
        "total_charges": 179.70
    }
    df_feat = feature_engineering(sample_input)
    assert df_feat.shape == (1, 37)
    assert list(df_feat.columns) == list(encoder)
    assert df_feat["risk_flag"].iloc[0] == 1
    assert df_feat["payment_risk_flag"].iloc[0] == 1
    assert df_feat["total_services"].iloc[0] == 3  # Phone + TV + Movies
    assert df_feat["tenure_group_13-24"].iloc[0] == 0
    assert df_feat["tenure_group_49+"].iloc[0] == 0

def test_api_health():
    """Verify health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["features_count"] == 37

def test_api_home_page():
    """Verify home page HTML render."""
    response = client.get("/")
    assert response.status_code == 200
    assert "NexaTel" in response.text
    assert "text/html" in response.headers["content-type"]

def test_api_model_info():
    """Verify model architecture endpoint."""
    response = client.get("/api/model-info")
    assert response.status_code == 200
    data = response.json()
    assert data["total_features"] == 37
    assert "LogisticRegression" in data["model_type"]
    assert len(data["features"]) == 37

def test_api_predict_high_risk():
    """Verify prediction for high-risk customer archetype."""
    payload = {
        "gender": "Female",
        "senior_citizen": 0,
        "partner": "No",
        "dependents": "No",
        "tenure": 2,
        "phone_service": "Yes",
        "multiple_lines": "No",
        "internet_service": "Fiber optic",
        "online_security": "No",
        "online_backup": "No",
        "device_protection": "No",
        "tech_support": "No",
        "streaming_tv": "Yes",
        "streaming_movies": "Yes",
        "contract": "Month-to-month",
        "paperless_billing": "Yes",
        "payment_method": "Electronic check",
        "monthly_charges": 89.85,
        "total_charges": 179.70
    }
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["prediction"] == 1
    assert data["prediction_label"] == "Churn"
    assert data["churn_probability"] > 0.65
    assert data["risk_level"] == "High"
    assert len(data["explanation"]["top_risk_factors"]) > 0
    assert len(data["recommendations"]) > 0

def test_api_predict_loyal():
    """Verify prediction for loyal customer archetype."""
    payload = {
        "gender": "Male",
        "senior_citizen": 0,
        "partner": "Yes",
        "dependents": "Yes",
        "tenure": 65,
        "phone_service": "Yes",
        "multiple_lines": "Yes",
        "internet_service": "DSL",
        "online_security": "Yes",
        "online_backup": "Yes",
        "device_protection": "Yes",
        "tech_support": "Yes",
        "streaming_tv": "No",
        "streaming_movies": "No",
        "contract": "Two year",
        "paperless_billing": "No",
        "payment_method": "Bank transfer (automatic)",
        "monthly_charges": 60.00,
        "total_charges": 3900.00
    }
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["prediction"] == 0
    assert data["prediction_label"] == "No Churn"
    assert data["churn_probability"] < 0.15
    assert data["risk_level"] == "Low"

def test_api_sample_csv_download():
    """Verify sample CSV download endpoint."""
    response = client.get("/api/sample-csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment; filename=nexatel_sample_customers.csv" in response.headers["content-disposition"]
    df = pd.read_csv(io.StringIO(response.text))
    assert len(df) >= 5
    assert "MonthlyCharges" in df.columns or "monthly_charges" in df.columns

def test_api_batch_predict():
    """Verify batch CSV prediction."""
    csv_content = """customerID,gender,SeniorCitizen,Partner,Dependents,tenure,PhoneService,MultipleLines,InternetService,OnlineSecurity,OnlineBackup,DeviceProtection,TechSupport,StreamingTV,StreamingMovies,Contract,PaperlessBilling,PaymentMethod,MonthlyCharges,TotalCharges
NX-001,Female,0,No,No,2,Yes,No,Fiber optic,No,No,No,No,Yes,Yes,Month-to-month,Yes,Electronic check,89.85,179.70
NX-002,Male,0,Yes,Yes,65,Yes,Yes,DSL,Yes,Yes,Yes,Yes,No,No,Two year,No,Bank transfer (automatic),60.00,3900.00
"""
    files = {"file": ("test.csv", csv_content, "text/csv")}
    response = client.post("/api/batch-predict", files=files)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["total_records"] == 2
    assert len(data["all_results"]) == 2
    assert data["all_results"][0]["predicted_churn"] == "Churn"
    assert data["all_results"][1]["predicted_churn"] == "No Churn"
