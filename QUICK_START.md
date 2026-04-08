# Quick Start Guide - Run the System

## Prerequisites

- Python 3.8+ installed
- Node.js 16+ installed  
- Git (optional)

## 1️⃣ Terminal 1: Start Backend

```bash
# Navigate to backend folder
cd backend

# Create virtual environment (Windows)
python -m venv venv
venv\Scripts\activate

# Create virtual environment (Mac/Linux)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install fastapi uvicorn pandas numpy scikit-learn spacy imbalanced-learn

# Download spaCy model (first time only - large file)
python -m spacy download en_core_web_md

# Start the server
python -m uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

**Expected Output:**

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

✅ Backend is ready at: `http://localhost:8000`

---

## 2️⃣ Terminal 2: Start Frontend

```bash
# Open new terminal, navigate to frontend
cd frontend

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

**Expected Output:**

```
  ➜  Local:   http://localhost:5173/
  ➜  press h to show help
```

✅ Frontend is ready at: `http://localhost:5173`

---

## 3️⃣ Open Browser & Test

1. Go to: **`http://localhost:5173`**
2. You should see the "Fact Check AI" interface

### Test Cases (Copy & Paste)

**Test 1: Factual Answer ✓**

```
Context:
The Great Wall of China is approximately 13,000 miles long. It was built over many centuries, primarily during the Ming Dynasty (1368-1644 CE). The wall was constructed to protect against invasions from northern nomadic groups.

Question:
How long is the Great Wall of China?

Answer:
The Great Wall of China is approximately 13,000 miles in length and was built over many centuries.

Expected Result: ✓ FACTUAL (High confidence 85%+)
```

**Test 2: Contradiction ✗**

```
Context:
Water freezes at 0°C (32°F) under normal atmospheric pressure. This is the phase transition between liquid and solid water. Salt can lower the freezing point.

Question:
At what temperature does water freeze?

Answer:
Water freezes at 50°C under normal conditions.

Expected Result: ✗ CONTRADICTION (High confidence 70%+)
```

**Test 3: Irrelevant ⚠️**

```
Context:
Photosynthesis is the biochemical process by which plants convert light energy (usually from the sun) into chemical energy. It occurs in the chloroplasts of plant cells.

Question:
What is photosynthesis?

Answer:
The color blue is often associated with the sky and represents calmness in many cultures around the world.

Expected Result: ⚠️ IRRELEVANT (High confidence 65%+)
```

---

## 🎯 How to Interpret Results

The system returns three metrics:

### 1. **Prediction** (Main Label)

- ✓ **FACTUAL**: Answer accurately reflects the concept and context
- ✗ **CONTRADICTION**: Answer contradicts the context or negates the question
- ⚠️ **IRRELEVANT**: Answer doesn't address the question topic

### 2. **Confidence** (0-100%)

- **90%+**: Very high confidence in prediction
- **70-90%**: High confidence
- **50-70%**: Moderate confidence - review carefully
- **<50%**: Low confidence - result should be verified

### 3. **Probability Breakdown**

Shows confidence for each class:

```
Factual:        85%
Contradiction:  10%
Irrelevant:     5%
```

### 4. **NLP Feature Breakdown** (Advanced)

Shows which linguistic features influenced the decision:

| Feature | Meaning | High = |
|---------|---------|---------|
| `ent_overlap_qa` | Entity match (Q ↔ A) | Similar named entities |
| `ent_overlap_ac` | Entity match (A ↔ Context) | Answer grounded in context |
| `pos_overlap` | Grammar structure match | Similar sentence patterns |
| `semantic_sim_qa` | Meaning similarity (Q ↔ A) | **Most important** |
| `semantic_sim_ac` | Meaning similarity (A ↔ Context) | Answer reflects context |
| `jaccard_qa` | Word overlap | Shared vocabulary |
| `negation_mismatch` | 0 = consistent negation | No contradictory negations |

---

## ❓ Troubleshooting

### Backend Won't Start

**Error: "ModuleNotFoundError: No module named 'spacy'"**

```bash
pip install spacy
python -m spacy download en_core_web_md
```

**Error: "Models not found"**

```bash
# Verify files exist:
# - backend/models/factuality_model_rf.pkl
# - backend/models/factuality_vectorizer.pkl
# - backend/models/type_mapping.pkl
```

**Error: "Port 8000 already in use"**

```bash
# Use different port
python -m uvicorn app:app --port 8001
# Update frontend API_URL to http://localhost:8001
```

### Frontend Won't Start

**Error: "npm: command not found"**

- Download Node.js from <https://nodejs.org/>

**Error: "Port 5173 already in use"**

```bash
npm run dev -- --port 3000
# Then go to http://localhost:3000
```

### API Connection Error

**Error: "Failed to get prediction. Ensure backend is running."**

1. Check if backend terminal shows "Uvicorn running"
2. Try: `http://localhost:8000/health` in browser - should return `{"status":"ok"}`
3. Check frontend API_URL is correct

---

## 📊 System Architecture

```
USER INPUT
    ↓
Frontend (React)
    ↓ POST /predict
Backend (FastAPI)
    ├─ Extract 7 NLP features (spaCy)
    ├─ Vectorize text (TF-IDF 5000 features)
    ├─ Combine into 5007-dim vector
    ├─ Run Random Forest model
    └─ Return JSON response
    ↓
Frontend displays result
```

---

## 🚀 Advanced: Training Your Own Model

The notebook `factual_check.ipynb` was already executed to generate the models.

**To retrain on new data:**

1. Update training data path in Cell 2 of notebook
2. Run all cells in order (will take ~30 mins for 21k samples)
3. New model artifacts will overwrite existing `.pkl` files
4. Restart backend to load new models

```python
# In notebook Cell 2:
df = pd.read_json('./data/your_custom_data.json')
# Must have columns: 'context', 'question', 'answer', 'type'
```

---

## 📝 Data Format for API

### Input (Frontend → Backend)

```json
{
  "context": "Background text or reference document",
  "question": "The educational question",
  "answer": "The answer to verify"
}
```

### Output (Backend → Frontend)

```json
{
  "prediction": "factual",
  "confidence": 0.92,
  "probabilities": {
    "factual": 0.92,
    "contradiction": 0.05,
    "irrelevant": 0.03
  },
  "feature_breakdown": {
    "ent_overlap_qa": 0.75,
    "ent_overlap_ac": 0.60,
    "pos_overlap": 0.85,
    "semantic_sim_qa": 0.89,
    "semantic_sim_ac": 0.91,
    "jaccard_qa": 0.65,
    "negation_mismatch": 0
  }
}
```

---

## 📚 Key Files & Their Purpose

```
factual-check-project/
├── factual_check.ipynb          ← Notebook: Training & feature engineering
├── INTEGRATION_GUIDE.md         ← Detailed architecture documentation
├── QUICK_START.md              ← This file
│
├── backend/
│   ├── app.py                  ← FastAPI server with /predict endpoint
│   ├── models/
│   │   ├── factuality_model_rf.pkl      ← Trained model (5007 features)
│   │   ├── factuality_vectorizer.pkl    ← TF-IDF vectorizer
│   │   └── type_mapping.pkl             ← Label encoder
│   └── requirements.txt         ← Python dependencies
│
└── frontend/
    ├── src/App.jsx             ← React component with UI
    ├── src/App.css             ← Styling
    ├── package.json            ← NPM dependencies
    └── vite.config.js          ← Build configuration
```

---

## ✨ What Happens Behind the Scenes

When you submit: "Is 2+2=4?" with context and question:

1. **Frontend** sends HTTP POST to backend
2. **Backend receives** context, question, answer
3. **spaCy processes** text to extract 7 NLP features
4. **TF-IDF vectorizer** converts text to 5000 numerical features
5. **Random Forest model** receives 5007-dimensional input
6. **Model predicts** which of 3 classes (0="factual", 1="contradiction", 2="irrelevant")
7. **Backend calculates** confidence and probabilities
8. **Backend returns** JSON with prediction + feature breakdown
9. **Frontend displays** colorful result card with explanation
10. **User sees** ✓/✗/⚠ icon + confidence % + detailed breakdown

**Total latency:** <2 seconds

---

## 🎓 Example Workflow

### Step 1: Fill Form

```
CONTEXT:
"Newton's Laws of Motion describe how objects move. 
The First Law states that objects in motion remain in motion 
unless acted upon by an external force."

QUESTION:
"What is Newton's First Law?"

ANSWER:
"Newton's First Law describes how objects maintain their motion 
unless acted upon by external forces."
```

### Step 2: Click "Check Factuality"

### Step 3: See Results

```
✓ FACTUAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 92%

Factual         92%
Contradiction    5%
Irrelevant       3%

NLP Feature Analysis:
- ent_overlap_qa:    0.750
- ent_overlap_ac:    0.800  ← High entity match with context
- semantic_sim_qa:   0.923  ← High meaning similarity
- semantic_sim_ac:   0.891  ← Answer reflects context
- jaccard_qa:        0.650
- pos_overlap:       0.833
- negation_mismatch: 0      ← No conflicting negations
```

---

## 🔐 Security Notes

For **production deployment**:

1. ⚠️ Change CORS settings from `["*"]` to specific domains
2. ⚠️ Add rate limiting to /predict endpoint
3. ⚠️ Validate input lengths (max 5000 chars per field)
4. ⚠️ Add authentication if needed
5. ⚠️ Monitor predictions for data drift
6. ⚠️ Log all predictions for auditing

---

**Ready to go! Run the quick start commands above. The system should be fully operational in 2-3 minutes.**
