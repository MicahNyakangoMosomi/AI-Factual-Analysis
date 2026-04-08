from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import numpy as np
import spacy
import pickle
import os

# Load spaCy
try:
    nlp = spacy.load('en_core_web_md')
except:
    # Fallback if not loaded
    import subprocess
    subprocess.run(['python', '-m', 'spacy', 'download', 'en_core_web_md'])
    nlp = spacy.load('en_core_web_md')

app = FastAPI(title="Factual Check API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load artifacts
MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')
model_path = os.path.join(MODELS_DIR, 'factuality_model_rf.pkl')
vectorizer_path = os.path.join(MODELS_DIR, 'factuality_vectorizer.pkl')
mapping_path = os.path.join(MODELS_DIR, 'type_mapping.pkl')

model = None
vectorizer = None
type_mapping = None

def load_models():
    global model, vectorizer, type_mapping
    if os.path.exists(model_path) and os.path.exists(vectorizer_path) and os.path.exists(mapping_path):
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        with open(vectorizer_path, 'rb') as f:
            vectorizer = pickle.load(f)
        with open(mapping_path, 'rb') as f:
            type_mapping = pickle.load(f)
        return True
    return False

load_models()

class FactCheckRequest(BaseModel):
    """Input: context, question, answer - all strings to verify"""
    context: str
    question: str
    answer: str

class FactCheckResponse(BaseModel):
    """Output: prediction label, confidence, detailed probabilities"""
    prediction: str  # 'factual', 'contradiction', 'irrelevant'
    confidence: float
    probabilities: dict
    feature_breakdown: dict

def extract_nlp_features_single(context, question, answer):
    q_doc = nlp(question)
    a_doc = nlp(answer)
    c_doc = nlp(context)
    
    # Entity overlap
    entities_q = set(ent.text.lower() for ent in q_doc.ents) 
    entities_a = set(ent.text.lower() for ent in a_doc.ents)
    entities_c = set(ent.text.lower() for ent in c_doc.ents)
    ent_overlap_qa = len(entities_q.intersection(entities_a)) / max(len(entities_q.union(entities_a)), 1)
    ent_overlap_ac = len(entities_a.intersection(entities_c)) / max(len(entities_a.union(entities_c)), 1)
    
    # POS overlap
    pos_q = set(token.pos_ for token in q_doc)
    pos_a = set(token.pos_ for token in a_doc)
    pos_overlap = len(pos_q.intersection(pos_a)) / max(len(pos_q.union(pos_a)), 1)
    
    # Semantic similarity
    sim_qa = q_doc.similarity(a_doc) if len(q_doc) > 0 and len(a_doc) > 0 else 0.0
    sim_ac = a_doc.similarity(c_doc) if len(a_doc) > 0 and len(c_doc) > 0 else 0.0
    
    # Lexical Jaccard
    tokens_q = set(q_doc.text.lower().split())
    tokens_a = set(a_doc.text.lower().split())
    jaccard_qa = len(tokens_q.intersection(tokens_a)) / max(len(tokens_q.union(tokens_a)), 1)
    
    # Negation mismatch
    neg_words = {'no', 'not', 'never', 'none', 'nothing', 'neither'}
    neg_q = sum(1 for token in q_doc if token.lower_ in neg_words)
    neg_a = sum(1 for token in a_doc if token.lower_ in neg_words)
    neg_mismatch = 1 if abs(neg_q - neg_a) > 0 else 0
    
    return [ent_overlap_qa, ent_overlap_ac, pos_overlap, sim_qa, sim_ac, jaccard_qa, neg_mismatch]

@app.post("/predict", response_model=None)
async def predict(req: FactCheckRequest):
    """
    Main prediction endpoint.
    
    Process:
    1. Extract 7 NLP features (entity overlap, semantic similarity, etc.)
    2. Vectorize combined text with TF-IDF (5000 features)
    3. Stack to create 5007-dimensional feature vector
    4. Run Random Forest prediction
    5. Return classification with confidence and feature explanations
    """
    global model, vectorizer, type_mapping
    
    if model is None:
        if not load_models():
            # Try running trainer if models missing
            try:
                import subprocess
                subprocess.run(['python', 'backend/model_trainer.py'])
                if not load_models():
                    raise HTTPException(status_code=500, detail="Models not found and training failed.")
            except:
                raise HTTPException(status_code=500, detail="Models failed to load or train.")

    # Step 1: Extract NLP Features (7 features)
    nlp_feats = extract_nlp_features_single(req.context, req.question, req.answer)
    nlp_array = np.array([nlp_feats])  # Shape: (1, 7)
    
    # Step 2: Vectorize using TF-IDF (5000 features)
    combined_text = f"{req.question} [Q] {req.answer} [A] {req.context}"
    X_text = vectorizer.transform([combined_text]).toarray()  # Shape: (1, 5000)
    
    # Step 3: Combine all features (5007 total)
    X = np.hstack([X_text, nlp_array])  # Shape: (1, 5007)
    
    # Step 4: Predict
    pred_idx = model.predict(X)[0]
    probs = model.predict_proba(X)[0]
    confidence = float(np.max(probs))
    
    # Step 5: Map back to labels
    inv_mapping = {v: k for k, v in type_mapping.items()}
    label = inv_mapping.get(pred_idx, "unknown")
    
    # Step 6: Build feature breakdown for explanation
    feature_names = ['ent_overlap_qa', 'ent_overlap_ac', 'pos_overlap', 
                     'semantic_sim_qa', 'semantic_sim_ac', 'jaccard_qa', 'negation_mismatch']
    feature_breakdown = {feature_names[i]: float(nlp_feats[i]) for i in range(len(nlp_feats))}
    
    return {
        "prediction": label,
        "confidence": confidence,
        "probabilities": {
            "factual": float(probs[type_mapping.get('factual', 0)]),
            "contradiction": float(probs[type_mapping.get('contradiction', 1)]),
            "irrelevant": float(probs[type_mapping.get('irrelevant', 2)])
        },
        "feature_breakdown": feature_breakdown
    }

@app.get("/health")
async def health():
    return {"status": "ok", "models_loaded": model is not None}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
