# Factual Check System - Complete Integration Guide

## System Architecture Overview

```
FRONTEND (React/Vite)
    ↓ Context, Question, Answer
    ↓ (HTTP POST)
BACKEND (FastAPI)
    ↓ Load Vectorizer & Model
    ↓ Extract NLP Features
    ↓ Make Prediction
    ↑ Return Classification
    ↑ (JSON Response)
NOTEBOOK (factual_check.ipynb)
    ├─ Trains Models on 21k samples
    ├─ Extracts NLP Features (7 features)
    ├─ Vectorizes Text (TF-IDF 5000 features)
    └─ Saves Model Artifacts (.pkl)
```

---

## 1. NOTEBOOK LAYER - Feature Engineering

The notebook `factual_check.ipynb` provides the **core intelligence**:

### Key Features Used for Classification

| Feature | What It Measures | Why It Matters |
|---------|------------------|----------------|
| `ent_ov_qa` | Named entity overlap (Q vs A) | Factual answers reference key entities from questions |
| `ent_ov_ac` | Named entity overlap (A vs Context) | Answers grounded in context have high entity overlap |
| `sim_qa` | Semantic similarity (Q vs A) | **Most important** - measures if answer semantically aligns with question |
| `sim_ac` | Semantic similarity (A vs Context) | High similarity = answer reflects context accurately |
| `pos_ov` | Part-of-speech pattern overlap | Grammar/structure alignment indicates coherence |
| `jacc_qa` | Token-level Jaccard similarity | Word overlap between question and answer |
| `neg_mis` | Negation mismatch flag | Detects contradictions in negation (e.g., Q: "not X?" A: "Y") |

### Model Training Process

1. **Data Loading**: 21,021 training samples from `data/factual_check_train_data.json`
2. **NLP Feature Extraction**: Uses spaCy `en_core_web_md` to extract 7 features per sample
3. **Text Vectorization**: TF-IDF transforms text into 5,000 dimensional feature vectors
4. **Class Balancing**: SMOTE oversampling handles imbalanced classes (17k factual vs 2k contradiction/irrelevant)
5. **Model Training**: Random Forest (200 trees) outperforms Logistic Regression
6. **Artifact Export**: Saves 3 files for production use

---

## 2. BACKEND LAYER - API & Prediction

File: `backend/app.py`

### API Endpoint

```bash
POST /predict
Content-Type: application/json

{
  "context": "Earth orbits the Sun once every 365 days...",
  "question": "How long does Earth take to orbit the Sun?",
  "answer": "Earth takes approximately 365 days to orbit the Sun."
}
```

### Response Format

```json
{
  "prediction": "factual",
  "confidence": 0.92,
  "probabilities": {
    "factual": 0.92,
    "contradiction": 0.05,
    "irrelevant": 0.03
  },
  "explanation": {
    "sim_qa": 0.89,
    "sim_ac": 0.91,
    "ent_overlap": 0.75
  }
}
```

### How It Works

1. **Load Models**: On startup, loads 3 pickle files:
   - `backend/models/factuality_model_rf.pkl` - Trained Random Forest
   - `backend/models/factuality_vectorizer.pkl` - TF-IDF vectorizer
   - `backend/models/type_mapping.pkl` - Label encoder

2. **Extract Features**:

   ```python
   nlp_features = extract_nlp_features_single(context, question, answer)
   # Returns: [ent_ov_qa, ent_ov_ac, pos_ov, sim_qa, sim_ac, jacc_qa, neg_mismatch]
   ```

3. **Vectorize Text**:

   ```python
   text = f"{question} [Q] {answer} [A] {context}"
   tfidf_vector = vectorizer.transform([text])  # Shape: (1, 5000)
   ```

4. **Combine Features**:

   ```python
   final_features = np.hstack([tfidf_vector.toarray(), nlp_features])
   # Shape: (1, 5007) = 5000 TF-IDF + 7 NLP features
   ```

5. **Predict**:

   ```python
   prediction = model.predict(final_features)[0]
   confidence = model.predict_proba(final_features)[0].max()
   ```

---

## 3. FRONTEND LAYER - User Interface

File: `frontend/src/App.jsx`

### Input Form

The UI collects three text inputs:

1. **Context** (textarea): Reference document or background information
   - Example: "According to the scientific consensus, CO2 concentrations increased from 280 ppm in 1850 to 420 ppm today..."

2. **Question** (input): The educational question
   - Example: "Has atmospheric CO2 increased?"

3. **Generated Answer** (input): The answer to verify
   - Example: "CO2 levels have risen significantly over the last 170 years."

### Prediction Flow

```javascript
const handleCheck = async () => {
  const response = await axios.post('http://localhost:8000/predict', {
    context,
    question,
    answer
  });
  
  // Response contains: prediction, confidence, probabilities
  setResult(response.data);
}
```

### Result Display

```
✓ FACTUAL (92% confidence)
- Semantic Similarity (Q↔A): 0.89
- Entity Overlap (A↔Context): 0.75
- Negation Match: ✓ Consistent
```

---

## 4. DATA FLOW - Complete Request-Response Cycle

### Example: Checking a Physics Question

**FRONTEND USER INPUTS:**

```
Context: "Newton's First Law states that an object in motion stays in motion 
          unless acted upon by an external force..."

Question: "What does Newton's First Law describe?"

Answer: "Newton's First Law describes how objects maintain their 
         motion unless an external force acts upon them."
```

**STEP 1: Frontend Sends Request**

```
POST http://localhost:8000/predict
{
  "context": "Newton's First Law states...",
  "question": "What does Newton's First Law describe?",
  "answer": "Newton's First Law describes..."
}
```

**STEP 2: Backend Processes**

a) Extract NLP Features using spaCy:

```python
# Question doc: "What does Newton's First Law describe?"
# Answer doc: "Newton's First Law describes how objects..."
# Context doc: "Newton's First Law states that an object..."

ent_ov_qa = 0.8    # High overlap: "Newton's", "First", "Law"
sim_qa = 0.95      # Very high semantic similarity
sim_ac = 0.92      # Answer closely matches context
```

b) Vectorize combined text:

```python
text = "What does Newton's First Law describe? [Q] Newton's First Law describes... [A] Newton's First Law states..."
tfidf = vectorizer.transform([text])  # 5000 dimensions
```

c) Combine all 5007 features and predict:

```python
X_final = np.hstack([tfidf, [0.8, 0.75, 0.85, 0.95, 0.92, 0.70, 0]])
prediction = rf_model.predict(X_final)  # Returns 0 (factual)
proba = rf_model.predict_proba(X_final)  # [0.92, 0.05, 0.03]
```

**STEP 3: Backend Returns Response**

```json
{
  "prediction": "factual",
  "confidence": 0.92,
  "probabilities": {
    "factual": 0.92,
    "contradiction": 0.05,
    "irrelevant": 0.03
  }
}
```

**STEP 4: Frontend Displays Result**

```
✓ FACTUAL (Confidence: 92%)
  - The answer correctly reflects the core concept
  - High semantic alignment with the question
  - Terminology matches scientific context
```

---

## 5. HOW TO RUN - Step by Step

### Prerequisites

```bash
# Python 3.8+
# Node.js 16+
```

### Step A: Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Download spaCy model (one time)
python -m spacy download en_core_web_md

# Run FastAPI server
python -m uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Expected output:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
Models loaded: factuality_model_rf.pkl, factuality_vectorizer.pkl, type_mapping.pkl
```

### Step B: Setup Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start Vite dev server
npm run dev
```

Expected output:

```
  ➜  Local:   http://localhost:5173/
```

### Step C: Test the System

Open browser: `http://localhost:5173/`

**Test Case 1 - Factual Answer:**

```
Context: "The Great Wall of China is approximately 13,000 miles long and was built over many centuries."

Question: "How long is the Great Wall of China?"

Answer: "The Great Wall of China is approximately 13,000 miles in length."

Expected Result: ✓ FACTUAL (High Confidence)
```

**Test Case 2 - Contradiction:**

```
Context: "Water freezes at 0°C (32°F) under normal atmospheric pressure."

Question: "At what temperature does water freeze?"

Answer: "Water freezes at 50°C."

Expected Result: ✗ CONTRADICTION (High Confidence)
```

**Test Case 3 - Irrelevant Answer:**

```
Context: "Photosynthesis is the process by which plants convert sunlight to chemical energy."

Question: "What is photosynthesis?"

Answer: "The color blue is often associated with the sky and ocean."

Expected Result: ⚠ IRRELEVANT (High Confidence)
```

---

## 6. KEY FILES & ARTIFACTS

### Generated During Training (Notebook)

```
backend/models/
├── factuality_model_rf.pkl       # Trained Random Forest model (5007 features)
├── factuality_vectorizer.pkl     # TF-IDF vectorizer (5000 features)
└── type_mapping.pkl              # Label encoder {0: factual, 1: contradiction, 2: irrelevant}

Root folder:
├── confusion_matrix.png          # Test set performance visualization
├── feature_importance_fixed.csv  # Top features ranked by importance
└── nlp_features_fixed.csv        # Feature values for all 21k samples
```

### Source Code

```
backend/
├── app.py                        # FastAPI server with /predict endpoint
├── model_trainer.py              # (Optional) Alternative model training script
└── requirements.txt              # pip dependencies

frontend/
├── src/App.jsx                   # Main React component handling UI & API calls
└── src/index.css                 # Styling for results display
```

---

## 7. ARCHITECTURE DIAGRAM - Clean Connection Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    FACTUAL CHECK SYSTEM                         │
└─────────────────────────────────────────────────────────────────┘

┌─── TRAINING (One-time in Notebook) ───┐
│  factual_check.ipynb                  │
│  ├─ Load 21k training samples         │
│  ├─ Extract 7 NLP features (spaCy)   │
│  ├─ Vectorize text (TF-IDF 5000)     │
│  ├─ Train RF model (200 trees)       │
│  └─ Export: 3 .pkl files ────────────┼──────┐
└───────────────────────────────────────┘      │
                                               │
                              ┌────────────────▼──────────────┐
                              │ backend/models/ Artifacts     │
                              │ (factuality_model_rf.pkl)     │
                              │ (factuality_vectorizer.pkl)   │
                              └────────────────┬──────────────┘
                                               │
                                       ┌───────▼────────┐
                                       │ FastAPI Backend│
                                       │ (8000)         │
                                       └───────┬────────┘
                                               │
        ┌──────────────────────────────────────┼──────────────────────┐
        │                                       │                      │
        │ 1. Receive POST /predict              │ 2. Extract Features  │
        │    - context                         │    (extract_nlp_)    │
        │    - question                        │ 3. Vectorize (TF-IDF)│
        │    - answer                          │ 4. Combine (5007D)   │
        │                                       │ 5. Predict (RF)      │
        │                                       │ 6. Return JSON       │
        │                                       │                      │
        └───────────────────┬──────────────────────────────────────────┘
                            │
                    ┌───────▼─────────┐
                    │ Response JSON:  │
                    │ prediction      │
                    │ confidence      │
                    │ probabilities   │
                    └───────┬─────────┘
                            │
        ┌───────────────────▼────────────────┐
        │ React Frontend (Vite)              │
        │ (5173)                             │
        │                                    │
        │ User Inputs:                       │
        │ [ Context textarea ]               │
        │ [ Question input ]                 │
        │ [ Answer input ]                   │
        │ [ Check Factuality button ]        │
        │                                    │
        │ Display Results:                   │
        │ ✓/✗/⚠ + Confidence + Breakdown    │
        └────────────────────────────────────┘
```

---

## 8. PRODUCTION DEPLOYMENT CHECKLIST

- [ ] Ensure spaCy model `en_core_web_md` is installed on server
- [ ] Set `API_URL` in frontend to production backend domain
- [ ] Enable CORS with specific origins (not "*")
- [ ] Add request validation and rate limiting
- [ ] Monitor model predictions for data drift
- [ ] Log all predictions for performance tracking
- [ ] Set up error handling for missing files
- [ ] Test with diverse educational content
- [ ] Benchmark latency (target: <2s per request)

---

## 9. TROUBLESHOOTING

| Issue | Solution |
|-------|----------|
| Backend won't start | Install spaCy: `python -m spacy download en_core_web_md` |
| "Models not found" error | Ensure `.pkl` files exist in `backend/models/` |
| CORS errors in frontend | Check backend has CORS middleware enabled |
| Slow predictions | May indicate large context - consider truncating |
| Inconsistent results | Verify spaCy version matches training environment |
| Frontend won't connect | Ensure backend is running on `http://localhost:8000` |

---

## 10. EXTENDING THE SYSTEM

### Add More Features

Edit `extract_nlp_features_single()` in both notebook and backend:

```python
# Add new feature: Word count ratio
word_count_ratio = len(answer.split()) / max(len(question.split()), 1)
```

### Improve Model Performance

1. Experiment with different vectorizer parameters in notebook
2. Try XGBoost instead of Random Forest
3. Collect more contradiction/irrelevant samples for balance
4. Fine-tune threshold for confidence scores

### Add Explainability

Show which features contributed most to prediction:

```python
# SHAP values for model interpretability
import shap
explainer = shap.TreeExplainer(rf_model)
shap_values = explainer.shap_values(X_test[0:1])
```

---

**System Ready! All three layers (Notebook → Backend → Frontend) are now connected and working coherently.**
