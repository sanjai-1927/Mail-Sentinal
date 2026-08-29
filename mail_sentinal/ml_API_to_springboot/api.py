from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from contextlib import asynccontextmanager
import joblib
import re
import numpy as np
from datetime import datetime
import logging
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global predictor instance
predictor = None


# Pydantic models for request/response validation
class EmailRequest(BaseModel):
    """Single email prediction request"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sender": "support@bank.com",
                "subject": "Account Suspended - Immediate Action Required",
                "body": "Your account has been suspended. Click here to verify your identity immediately."
            }
        }
    )
    
    sender: Optional[str] = Field(default="", description="Email sender address")
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email body content")


class BatchEmailRequest(BaseModel):
    """Batch prediction request"""
    emails: List[EmailRequest] = Field(..., description="List of emails to analyze")


class PredictionResponse(BaseModel):
    """Prediction result"""
    prediction: str = Field(..., description="Classification: 'phishing' or 'legitimate'")
    confidence: float = Field(..., description="Confidence score (0-1)")
    riskLevel: str = Field(..., description="Risk level: Safe, Low, Medium, High, Critical")
    suspiciousIndicators: List[str] = Field(default=[], description="List of suspicious patterns found")
    probabilities: dict = Field(..., description="Probability scores for each class")
    sender: str = Field(default="", description="Email sender")
    timestamp: str = Field(..., description="Prediction timestamp")


class BatchPredictionResponse(BaseModel):
    """Batch prediction results"""
    predictions: List[PredictionResponse]
    total: int
    timestamp: str


class HealthResponse(BaseModel):
    """Health check response"""
    service: str
    status: str
    version: str
    model: Optional[dict] = None


class EmailPreprocessor:
    """Email text preprocessing"""
    
    @staticmethod
    def clean_text(text):
        if not text:
            return ""
        
        text = str(text).lower()
        text = re.sub(r'http\S+|www\.\S+', '', text)
        text = re.sub(r'\S+@\S+', '', text)
        text = re.sub(r'<.*?>', '', text)
        text = re.sub(r'[^a-zA-Z0-9\s.,!?]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    @staticmethod
    def combine_features(subject, body):
        subject = EmailPreprocessor.clean_text(subject)
        body = EmailPreprocessor.clean_text(body)
        combined = f"{subject} {subject} {body}"
        return combined


class PhishingPredictor:
    """ML model predictor"""
    
    def __init__(self, model_dir='models'):
        logger.info(f"Loading model from {model_dir}/...")
        
        try:
            self.model = joblib.load(f'{model_dir}/phishing_model.pkl')
            self.vectorizer = joblib.load(f'{model_dir}/tfidf_vectorizer.pkl')
            self.model_info = joblib.load(f'{model_dir}/model_info.pkl')
            self.preprocessor = EmailPreprocessor()
            
            logger.info("✓ Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise
    
    def predict(self, subject: str, body: str, sender: str = "") -> dict:
        """Make prediction on email"""
        
        combined_text = self.preprocessor.combine_features(subject, body)
        
        if not combined_text or len(combined_text) < 5:
            return {
                'prediction': 'unknown',
                'confidence': 0.0,
                'riskLevel': 'Low',
                'suspiciousIndicators': ['Insufficient content'],
                'probabilities': {'legitimate': 0.5, 'phishing': 0.5}
            }
        
        # Vectorize and predict
        text_tfidf = self.vectorizer.transform([combined_text])
        prediction = self.model.predict(text_tfidf)[0]
        probability = self.model.predict_proba(text_tfidf)[0]
        
        confidence = float(probability[prediction])
        result = 'phishing' if prediction == 1 else 'legitimate'
        
        # Risk level
        if result == 'phishing':
            if confidence >= 0.9:
                risk_level = 'Critical'
            elif confidence >= 0.75:
                risk_level = 'High'
            elif confidence >= 0.6:
                risk_level = 'Medium'
            else:
                risk_level = 'Low'
        else:
            risk_level = 'Safe'
        
        suspicious_indicators = self._check_suspicious_patterns(subject, body, sender)
        
        return {
            'prediction': result,
            'confidence': round(confidence, 4),
            'riskLevel': risk_level,
            'suspiciousIndicators': suspicious_indicators,
            'probabilities': {
                'legitimate': round(float(probability[0]), 4),
                'phishing': round(float(probability[1]), 4)
            }
        }
    
    def _check_suspicious_patterns(self, subject: str, body: str, sender: str) -> List[str]:
        """Detect suspicious patterns"""
        indicators = []
        full_text = f"{subject} {body}".lower()
        
        urgent_keywords = ['urgent', 'immediate', 'action required', 'verify now', 'suspended']
        threat_keywords = ['account will be closed', 'unusual activity', 'security alert']
        financial_keywords = ['wire transfer', 'payment', 'invoice', 'refund']
        
        if any(kw in full_text for kw in urgent_keywords):
            indicators.append('Urgent language detected')
        if any(kw in full_text for kw in threat_keywords):
            indicators.append('Threatening content')
        if any(kw in full_text for kw in financial_keywords):
            indicators.append('Financial request')
        if re.search(r'http|www\.', body or ''):
            indicators.append('Contains external links')
        
        return indicators


# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Load the model
    global predictor
    logger.info("Starting up...")
    predictor = PhishingPredictor(model_dir='models')
    logger.info("API is ready")
    
    yield
    
    # Shutdown: cleanup (if needed)
    logger.info("Shutting down...")


# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Email Phishing Detection API",
    description="ML-powered API for detecting phishing emails",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for Spring Boot origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        service="Email Phishing Detection API",
        status="running",
        version="1.0.0",
        model=predictor.model_info if predictor else None
    )


@app.post("/api/predict", response_model=PredictionResponse)
async def predict_email(email: EmailRequest):
    """
    Predict if an email is phishing
    
    - **sender**: Email sender address (optional)
    - **subject**: Email subject line
    - **body**: Email body content
    
    Returns prediction with confidence score and risk level
    """
    if not predictor:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        result = predictor.predict(email.subject, email.body, email.sender)
        result['sender'] = email.sender
        result['timestamp'] = datetime.utcnow().isoformat()
        
        logger.info(f"Prediction: {result['prediction']} (confidence: {result['confidence']:.2f})")
        
        return PredictionResponse(**result)
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/batch-predict", response_model=BatchPredictionResponse)
async def batch_predict(batch: BatchEmailRequest):
    """
    Batch prediction for multiple emails
    
    Analyzes multiple emails in a single request
    """
    if not predictor:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        results = []
        for email in batch.emails:
            result = predictor.predict(email.subject, email.body, email.sender)
            result['sender'] = email.sender
            result['timestamp'] = datetime.utcnow().isoformat()
            results.append(PredictionResponse(**result))
        
        return BatchPredictionResponse(
            predictions=results,
            total=len(results),
            timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats")
async def get_stats():
    """Get model statistics and info"""
    if not predictor:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    return {
        'model_info': predictor.model_info,
        'status': 'loaded',
        'timestamp': datetime.utcnow().isoformat()
    }


if __name__ == "__main__":
    uvicorn.run(
        "api:app",  # Changed from "app:app" to "api:app"
        host="0.0.0.0",
        port=5000,
        reload=True  # Enable auto-reload for development
    )