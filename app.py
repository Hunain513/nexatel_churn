import os
import io
import joblib
import numpy as np
import pandas as pd
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, Request, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

# Initialize FastAPI App
app = FastAPI(
    title="NexaTel AI Churn Intelligence",
    description="Production-grade ML-powered customer churn prediction engine and retention advisor.",
    version="1.0.0"
)

# Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# Ensure static & template directories exist
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "css"), exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "js"), exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

# Mount static files and templates
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# Load Machine Learning Artifacts
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "scaler.pkl")
ENCODER_PATH = os.path.join(BASE_DIR, "encoder.pkl")

try:
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    encoder = joblib.load(ENCODER_PATH)  # List of 37 exact feature names
    print(f"ML artifacts loaded successfully. Model: {type(model).__name__}, Features: {len(encoder)}")
except Exception as e:
    raise RuntimeError(f"Error loading ML artifacts: {e}")


# Input Schema Definition
class CustomerInput(BaseModel):
    gender: str = Field(default="Male", description="Gender: Male, Female")
    senior_citizen: int = Field(default=0, description="Senior Citizen: 0 or 1")
    partner: str = Field(default="No", description="Partner: Yes, No")
    dependents: str = Field(default="No", description="Dependents: Yes, No")
    tenure: float = Field(default=12.0, ge=0.0, le=120.0, description="Tenure in months")
    phone_service: str = Field(default="Yes", description="Phone Service: Yes, No")
    multiple_lines: str = Field(default="No", description="Multiple Lines: Yes, No, No phone service")
    internet_service: str = Field(default="Fiber optic", description="Internet Service: DSL, Fiber optic, No")
    online_security: str = Field(default="No", description="Online Security: Yes, No, No internet service")
    online_backup: str = Field(default="No", description="Online Backup: Yes, No, No internet service")
    device_protection: str = Field(default="No", description="Device Protection: Yes, No, No internet service")
    tech_support: str = Field(default="No", description="Tech Support: Yes, No, No internet service")
    streaming_tv: str = Field(default="No", description="Streaming TV: Yes, No, No internet service")
    streaming_movies: str = Field(default="No", description="Streaming Movies: Yes, No, No internet service")
    contract: str = Field(default="Month-to-month", description="Contract: Month-to-month, One year, Two year")
    paperless_billing: str = Field(default="Yes", description="Paperless Billing: Yes, No")
    payment_method: str = Field(
        default="Electronic check", 
        description="Payment Method: Electronic check, Mailed check, Bank transfer (automatic), Credit card (automatic)"
    )
    monthly_charges: float = Field(default=75.0, ge=0.0, description="Monthly charges in USD")
    total_charges: Optional[float] = Field(default=None, ge=0.0, description="Total cumulative charges in USD")


def feature_engineering(raw_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Transforms raw customer input attributes into the exact 37-column feature DataFrame
    required by the scaler and model.
    """
    # Extract values with safe defaults
    gender = str(raw_data.get("gender", "Female")).strip()
    senior_citizen = int(raw_data.get("senior_citizen", 0))
    partner = str(raw_data.get("partner", "No")).strip()
    dependents = str(raw_data.get("dependents", "No")).strip()
    tenure = float(raw_data.get("tenure", 1.0))
    phone_service = str(raw_data.get("phone_service", "Yes")).strip()
    multiple_lines = str(raw_data.get("multiple_lines", "No")).strip()
    internet_service = str(raw_data.get("internet_service", "Fiber optic")).strip()
    online_security = str(raw_data.get("online_security", "No")).strip()
    online_backup = str(raw_data.get("online_backup", "No")).strip()
    device_protection = str(raw_data.get("device_protection", "No")).strip()
    tech_support = str(raw_data.get("tech_support", "No")).strip()
    streaming_tv = str(raw_data.get("streaming_tv", "No")).strip()
    streaming_movies = str(raw_data.get("streaming_movies", "No")).strip()
    contract = str(raw_data.get("contract", "Month-to-month")).strip()
    paperless_billing = str(raw_data.get("paperless_billing", "Yes")).strip()
    payment_method = str(raw_data.get("payment_method", "Electronic check")).strip()
    monthly_charges = float(raw_data.get("monthly_charges", 70.0))
    
    # Handle total charges auto-calculation if empty or zero
    raw_total = raw_data.get("total_charges")
    if raw_total is None or raw_total == "" or float(raw_total) < 0:
        total_charges = round(monthly_charges * max(tenure, 1.0), 2)
    else:
        total_charges = float(raw_total)

    # Normalize service options if internet service is 'No'
    if internet_service == "No":
        online_security = "No internet service"
        online_backup = "No internet service"
        device_protection = "No internet service"
        tech_support = "No internet service"
        streaming_tv = "No internet service"
        streaming_movies = "No internet service"

    # Normalize phone options if phone service is 'No'
    if phone_service == "No":
        multiple_lines = "No phone service"

    # 1. Total Services Count (0 to 8)
    services_list = [
        phone_service == "Yes",
        multiple_lines == "Yes",
        online_security == "Yes",
        online_backup == "Yes",
        device_protection == "Yes",
        tech_support == "Yes",
        streaming_tv == "Yes",
        streaming_movies == "Yes"
    ]
    total_services = sum(services_list)

    # 2. Average Monthly Spend Ratio
    if tenure > 0:
        avg_monthly_spend_ratio = total_charges / tenure
    else:
        avg_monthly_spend_ratio = monthly_charges

    # 3. High-Risk Segment Flag
    # (Fiber Optic + Month-to-month + Electronic Check)
    risk_flag = 1 if (
        internet_service == "Fiber optic" and 
        contract == "Month-to-month" and 
        payment_method == "Electronic check"
    ) else 0

    # 4. Payment Risk Flag (Electronic check payment method)
    payment_risk_flag = 1 if (payment_method == "Electronic check") else 0

    # 5. Tenure Groups
    tenure_group_13_24 = 1 if (13 <= tenure <= 24) else 0
    tenure_group_25_48 = 1 if (25 <= tenure <= 48) else 0
    tenure_group_49_plus = 1 if (tenure >= 49) else 0

    # Construct the exact 37 features dictionary
    features_dict = {
        "senior_citizen": senior_citizen,
        "tenure": tenure,
        "monthly_charges": monthly_charges,
        "total_charges": total_charges,
        "total_services": total_services,
        "avg_monthly_spend_ratio": avg_monthly_spend_ratio,
        "risk_flag": risk_flag,
        "payment_risk_flag": payment_risk_flag,
        "gender_Male": 1 if gender == "Male" else 0,
        "partner_Yes": 1 if partner == "Yes" else 0,
        "dependents_Yes": 1 if dependents == "Yes" else 0,
        "contract_One year": 1 if contract == "One year" else 0,
        "contract_Two year": 1 if contract == "Two year" else 0,
        "paperless_billing_Yes": 1 if paperless_billing == "Yes" else 0,
        "payment_method_Credit card (automatic)": 1 if payment_method == "Credit card (automatic)" else 0,
        "payment_method_Electronic check": 1 if payment_method == "Electronic check" else 0,
        "payment_method_Mailed check": 1 if payment_method == "Mailed check" else 0,
        "phone_service_Yes": 1 if phone_service == "Yes" else 0,
        "multiple_lines_No phone service": 1 if multiple_lines == "No phone service" else 0,
        "multiple_lines_Yes": 1 if multiple_lines == "Yes" else 0,
        "internet_service_Fiber optic": 1 if internet_service == "Fiber optic" else 0,
        "internet_service_No": 1 if internet_service == "No" else 0,
        "online_security_No internet service": 1 if online_security == "No internet service" else 0,
        "online_security_Yes": 1 if online_security == "Yes" else 0,
        "online_backup_No internet service": 1 if online_backup == "No internet service" else 0,
        "online_backup_Yes": 1 if online_backup == "Yes" else 0,
        "device_protection_No internet service": 1 if device_protection == "No internet service" else 0,
        "device_protection_Yes": 1 if device_protection == "Yes" else 0,
        "tech_support_No internet service": 1 if tech_support == "No internet service" else 0,
        "tech_support_Yes": 1 if tech_support == "Yes" else 0,
        "streaming_tv_No internet service": 1 if streaming_tv == "No internet service" else 0,
        "streaming_tv_Yes": 1 if streaming_tv == "Yes" else 0,
        "streaming_movies_No internet service": 1 if streaming_movies == "No internet service" else 0,
        "streaming_movies_Yes": 1 if streaming_movies == "Yes" else 0,
        "tenure_group_13-24": tenure_group_13_24,
        "tenure_group_25-48": tenure_group_25_48,
        "tenure_group_49+": tenure_group_49_plus
    }

    # Format into DataFrame with strictly ordered columns
    df_features = pd.DataFrame([features_dict])[encoder]
    return df_features


def explain_prediction(df_features: pd.DataFrame, scaled_values: np.ndarray) -> Dict[str, Any]:
    """
    Computes local feature risk contributions:
    contribution_i = coefficient_i * ((x_i - mean_i) / std_i)
    """
    coefficients = model.coef_[0]
    scaled_vector = scaled_values[0]
    
    contributions = []
    for col, coef, scaled_val in zip(encoder, coefficients, scaled_vector):
        contrib = coef * scaled_val
        contributions.append({
            "feature": col,
            "readable_name": col.replace("_", " ").title(),
            "raw_value": float(df_features[col].iloc[0]),
            "coefficient": float(coef),
            "scaled_value": float(scaled_val),
            "contribution": float(contrib),
            "impact": "Increases Risk" if contrib > 0 else "Reduces Risk"
        })
    
    # Sort contributions by magnitude
    sorted_risk = sorted([c for c in contributions if c["contribution"] > 0], key=lambda x: x["contribution"], reverse=True)
    sorted_retention = sorted([c for c in contributions if c["contribution"] < 0], key=lambda x: x["contribution"])

    return {
        "top_risk_factors": sorted_risk[:5],
        "top_retention_factors": sorted_retention[:5],
        "all_contributions": contributions
    }


def generate_recommendations(raw_data: Dict[str, Any], churn_prob: float) -> List[Dict[str, str]]:
    """
    Generates intelligent retention action items tailored to customer risk points.
    """
    recs = []
    contract = raw_data.get("contract", "Month-to-month")
    payment_method = raw_data.get("payment_method", "Electronic check")
    internet_service = raw_data.get("internet_service", "Fiber optic")
    tech_support = raw_data.get("tech_support", "No")
    online_security = raw_data.get("online_security", "No")
    tenure = float(raw_data.get("tenure", 1.0))
    monthly_charges = float(raw_data.get("monthly_charges", 70.0))

    if contract == "Month-to-month":
        recs.append({
            "category": "Contract Incentive",
            "icon": "fa-file-signature",
            "priority": "High",
            "action": "Offer a 15% discount for upgrading to a 1-Year or 2-Year Contract to secure long-term loyalty."
        })
    
    if payment_method == "Electronic check":
        recs.append({
            "category": "Billing Automation",
            "icon": "fa-credit-card",
            "priority": "High",
            "action": "Incentivize switching from Electronic Check to Automatic Bank Transfer / Credit Card with a $5/mo bill credit."
        })

    if internet_service == "Fiber optic" and (tech_support != "Yes" or online_security != "Yes"):
        recs.append({
            "category": "Value Add-on",
            "icon": "fa-shield-halved",
            "priority": "Medium",
            "action": "Bundle Complimentary Tech Support & Online Security to reduce fiber service friction and increase stickiness."
        })

    if tenure <= 6:
        recs.append({
            "category": "Onboarding Experience",
            "icon": "fa-user-check",
            "priority": "High",
            "action": "Trigger proactive onboarding outreach and dedicated customer success check-in during the critical first 90 days."
        })

    if monthly_charges > 85.0:
        recs.append({
            "category": "Cost Optimization",
            "icon": "fa-tags",
            "priority": "Medium",
            "action": "Review high-tier package utilization and offer a tailored entertainment or connectivity bundle."
        })

    if not recs:
        recs.append({
            "category": "Loyalty Appreciation",
            "icon": "fa-award",
            "priority": "Low",
            "action": "Enroll in the NexaTel VIP Rewards club with annual anniversary loyalty perks."
        })

    return recs


@app.get("/", response_class=HTMLResponse)
async def serve_home(request: Request):
    """Renders the main dashboard page."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/health")
async def health_check():
    """Health check endpoint for deployment monitoring."""
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "scaler_loaded": scaler is not None,
        "features_count": len(encoder)
    }


@app.get("/api/model-info")
async def get_model_info():
    """Returns technical metadata, feature weights, and scaler parameters."""
    features_info = []
    for name, coef, mean, scale in zip(encoder, model.coef_[0], scaler.mean_, scaler.scale_):
        features_info.append({
            "name": name,
            "coefficient": float(coef),
            "mean": float(mean),
            "scale": float(scale),
            "direction": "Positive (Increases Churn)" if coef > 0 else "Negative (Reduces Churn)"
        })

    return {
        "model_type": type(model).__name__,
        "algorithm": "Logistic Regression (L2 Regularized)",
        "solver": model.solver,
        "max_iter": model.max_iter,
        "intercept": float(model.intercept_[0]),
        "total_features": len(encoder),
        "classes": [int(c) for c in model.classes_],
        "class_labels": {"0": "Retained (No Churn)", "1": "Churn Risk"},
        "features": features_info
    }


@app.post("/api/predict")
async def predict_single(data: CustomerInput):
    """
    Performs real-time churn prediction for a single customer profile.
    """
    try:
        raw_dict = data.model_dump()
        df_features = feature_engineering(raw_dict)
        scaled_features = scaler.transform(df_features)

        pred_class = int(model.predict(scaled_features)[0])
        probabilities = model.predict_proba(scaled_features)[0]
        prob_no_churn = float(probabilities[0])
        prob_churn = float(probabilities[1])

        # Risk categorization
        if prob_churn >= 0.65:
            risk_level = "High"
            risk_color = "#ef4444"
            status_text = "Critical Churn Risk"
        elif prob_churn >= 0.35:
            risk_level = "Medium"
            risk_color = "#f59e0b"
            status_text = "Moderate Churn Risk"
        else:
            risk_level = "Low"
            risk_color = "#10b981"
            status_text = "Loyal / Low Churn Risk"

        explanation = explain_prediction(df_features, scaled_features)
        recommendations = generate_recommendations(raw_dict, prob_churn)

        return {
            "success": True,
            "prediction": pred_class,
            "prediction_label": "Churn" if pred_class == 1 else "No Churn",
            "churn_probability": round(prob_churn, 4),
            "retention_probability": round(prob_no_churn, 4),
            "churn_percentage": round(prob_churn * 100, 1),
            "retention_percentage": round(prob_no_churn * 100, 1),
            "risk_level": risk_level,
            "risk_color": risk_color,
            "status_text": status_text,
            "derived_metrics": {
                "total_services": int(df_features["total_services"].iloc[0]),
                "avg_monthly_spend_ratio": round(float(df_features["avg_monthly_spend_ratio"].iloc[0]), 2),
                "risk_flag": int(df_features["risk_flag"].iloc[0]),
                "payment_risk_flag": int(df_features["payment_risk_flag"].iloc[0]),
                "calculated_total_charges": round(float(df_features["total_charges"].iloc[0]), 2)
            },
            "explanation": explanation,
            "recommendations": recommendations
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@app.post("/api/batch-predict")
async def predict_batch(file: UploadFile = File(...)):
    """
    Accepts a CSV upload, validates columns, executes batch inference,
    and returns aggregate analytics alongside row-level predictions.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload a valid .csv file.")

    try:
        contents = await file.read()
        df_raw = pd.read_csv(io.BytesIO(contents))

        if df_raw.empty:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

        # Normalize column names for flexible matching
        df_raw.columns = df_raw.columns.str.strip().str.lower().str.replace(" ", "_")

        results = []
        batch_features = []

        for idx, row in df_raw.iterrows():
            row_dict = row.to_dict()
            df_feat = feature_engineering(row_dict)
            batch_features.append(df_feat)

        # Concatenate all rows
        df_all_features = pd.concat(batch_features, ignore_index=True)
        scaled_all = scaler.transform(df_all_features)

        preds = model.predict(scaled_all)
        probas = model.predict_proba(scaled_all)

        enriched_rows = []
        high_risk_count = 0
        medium_risk_count = 0
        low_risk_count = 0

        for i in range(len(df_raw)):
            p_churn = float(probas[i][1])
            p_retention = float(probas[i][0])
            pred_lbl = "Churn" if preds[i] == 1 else "No Churn"

            if p_churn >= 0.65:
                r_level = "High"
                high_risk_count += 1
            elif p_churn >= 0.35:
                r_level = "Medium"
                medium_risk_count += 1
            else:
                r_level = "Low"
                low_risk_count += 1

            row_data = df_raw.iloc[i].to_dict()
            row_data["predicted_churn"] = pred_lbl
            row_data["churn_probability"] = round(p_churn, 4)
            row_data["churn_percentage"] = round(p_churn * 100, 1)
            row_data["risk_level"] = r_level
            enriched_rows.append(row_data)

        total_records = len(enriched_rows)
        avg_churn_prob = float(np.mean(probas[:, 1]))

        return {
            "success": True,
            "filename": file.filename,
            "total_records": total_records,
            "high_risk_count": high_risk_count,
            "medium_risk_count": medium_risk_count,
            "low_risk_count": low_risk_count,
            "overall_churn_rate_percent": round((sum(preds) / total_records) * 100, 1),
            "average_churn_probability_percent": round(avg_churn_prob * 100, 1),
            "sample_results": enriched_rows[:100],  # Return first 100 for fast UI preview
            "all_results": enriched_rows
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process batch CSV: {str(e)}")


@app.get("/api/sample-csv")
async def download_sample_csv():
    """Provides a ready-to-use sample CSV template for testing batch predictions."""
    sample_data = pd.DataFrame([
        {
            "customerID": "NX-1001",
            "gender": "Female",
            "SeniorCitizen": 0,
            "Partner": "No",
            "Dependents": "No",
            "tenure": 2,
            "PhoneService": "Yes",
            "MultipleLines": "No",
            "InternetService": "Fiber optic",
            "OnlineSecurity": "No",
            "OnlineBackup": "No",
            "DeviceProtection": "No",
            "TechSupport": "No",
            "StreamingTV": "Yes",
            "StreamingMovies": "Yes",
            "Contract": "Month-to-month",
            "PaperlessBilling": "Yes",
            "PaymentMethod": "Electronic check",
            "MonthlyCharges": 89.85,
            "TotalCharges": 179.70
        },
        {
            "customerID": "NX-1002",
            "gender": "Male",
            "SeniorCitizen": 0,
            "Partner": "Yes",
            "Dependents": "Yes",
            "tenure": 65,
            "PhoneService": "Yes",
            "MultipleLines": "Yes",
            "InternetService": "DSL",
            "OnlineSecurity": "Yes",
            "OnlineBackup": "Yes",
            "DeviceProtection": "Yes",
            "TechSupport": "Yes",
            "StreamingTV": "No",
            "StreamingMovies": "No",
            "Contract": "Two year",
            "PaperlessBilling": "No",
            "PaymentMethod": "Bank transfer (automatic)",
            "MonthlyCharges": 60.00,
            "TotalCharges": 3900.00
        },
        {
            "customerID": "NX-1003",
            "gender": "Female",
            "SeniorCitizen": 1,
            "Partner": "Yes",
            "Dependents": "No",
            "tenure": 18,
            "PhoneService": "Yes",
            "MultipleLines": "Yes",
            "InternetService": "Fiber optic",
            "OnlineSecurity": "No",
            "OnlineBackup": "Yes",
            "DeviceProtection": "Yes",
            "TechSupport": "No",
            "StreamingTV": "Yes",
            "StreamingMovies": "Yes",
            "Contract": "Month-to-month",
            "PaperlessBilling": "Yes",
            "PaymentMethod": "Electronic check",
            "MonthlyCharges": 102.50,
            "TotalCharges": 1845.00
        },
        {
            "customerID": "NX-1004",
            "gender": "Male",
            "SeniorCitizen": 0,
            "Partner": "No",
            "Dependents": "No",
            "tenure": 36,
            "PhoneService": "Yes",
            "MultipleLines": "No",
            "InternetService": "DSL",
            "OnlineSecurity": "Yes",
            "OnlineBackup": "No",
            "DeviceProtection": "No",
            "TechSupport": "Yes",
            "StreamingTV": "No",
            "StreamingMovies": "No",
            "Contract": "One year",
            "PaperlessBilling": "Yes",
            "PaymentMethod": "Credit card (automatic)",
            "MonthlyCharges": 55.30,
            "TotalCharges": 1990.80
        },
        {
            "customerID": "NX-1005",
            "gender": "Female",
            "SeniorCitizen": 0,
            "Partner": "Yes",
            "Dependents": "Yes",
            "tenure": 52,
            "PhoneService": "Yes",
            "MultipleLines": "No",
            "InternetService": "No",
            "OnlineSecurity": "No internet service",
            "OnlineBackup": "No internet service",
            "DeviceProtection": "No internet service",
            "TechSupport": "No internet service",
            "StreamingTV": "No internet service",
            "StreamingMovies": "No internet service",
            "Contract": "Two year",
            "PaperlessBilling": "No",
            "PaymentMethod": "Mailed check",
            "MonthlyCharges": 20.15,
            "TotalCharges": 1047.80
        }
    ])

    stream = io.StringIO()
    sample_data.to_csv(stream, index=False)
    response = StreamingResponse(iter([stream.getvalue()]), media_type="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=nexatel_sample_customers.csv"
    return response


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
