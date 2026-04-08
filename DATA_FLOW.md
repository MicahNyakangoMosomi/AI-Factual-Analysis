# System Data Flow Diagram

## Complete Architecture Flow

```
╔════════════════════════════════════════════════════════════════════════════╗
║                     FACTUAL CHECK SYSTEM - COMPLETE FLOW                  ║
╚════════════════════════════════════════════════════════════════════════════╝

┌──────────────────────────────────────────────────────────────────────────┐
│ 1. NOTEBOOK LAYER (factual_check.ipynb) - TRAINING                       │
│    [Executed once to generate model artifacts]                           │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  Load Training Data (21k samples)                                        │
│  ├─ context: "Earth orbits the Sun..."                                   │
│  ├─ question: "How long does Earth orbit?"                               │
│  ├─ answer: "365 days"                                                   │
│  └─ type: "factual" / "contradiction" / "irrelevant"                     │
│         ↓                                                                 │
│  Extract Features (7 per sample)                                         │
│  ├─ Entity Overlap (Named Entity Recognition) ----→ spaCy nlp()         │
│  ├─ POS Overlap (Part-of-Speech tagging)        ----→ spaCy nlp()       │
│  ├─ Semantic Similarity (Word Embeddings)       ----→ spaCy nlp()       │
│  ├─ Jaccard Similarity (Token matching)         ----→ Text split()      │
│  ├─ Negation Detection (Logical negations)      ----→ Manual match()    │
│  └─ Total: 7 numerical features × 21k samples  ----→ Shape: (21k, 7)   │
│         ↓                                                                 │
│  Vectorize Text (TF-IDF)                                                 │
│  ├─ Combine: question + "[Q]" + answer + "[A]" + context                │
│  ├─ Extract top 5000 important word patterns                             │
│  └─ Result: 5000 dimensional vector per sample  ----→ Shape: (21k, 5k)  │
│         ↓                                                                 │
│  Stack Features                                                           │
│  ├─ TF-IDF (5000) + NLP Features (7) = 5007 total dimensions             │
│  └─ Input matrix for model training              ----→ Shape: (21k, 5k7)│
│         ↓                                                                 │
│  Handle Class Imbalance                                                  │
│  ├─ Original: 17k factual, 1.8k contradiction, 1.7k irrelevant          │
│  ├─ Apply SMOTE oversampling to balance classes                         │
│  └─ Balanced: 41k factual, 41k contradiction, 41k irrelevant            │
│         ↓                                                                 │
│  Train Random Forest Model                                               │
│  ├─ Algorithm: 200 decision trees                                        │
│  ├─ Each tree learns patterns from 5007-dim features                    │
│  ├─ Outputs: class predictions + confidence probabilities               │
│  └─ Performance: 79% accuracy on test set                               │
│         ↓                                                                 │
│  EXPORT ARTIFACTS (3 pickle files)                                       │
│  ├─ factuality_model_rf.pkl ←────────────────┐  22 MB                   │
│  ├─ factuality_vectorizer.pkl               │  5 MB                    │
│  └─ type_mapping.pkl                         │  1 KB                    │
│                                               │                          │
│                  ┌──────────────────────────┴──────┐                     │
└──────────────────┼──────────────────────────────────┼──────────────────────┘
                   ↓                                  ↓
            [Saved to disk]                   [Ready for prediction]
                   
┌──────────────────────────────────────────────────────────────────────────┐
│ 2. BACKEND LAYER (backend/app.py) - INFERENCE SERVER                    │
│    [Running continuously on port 8000]                                   │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│ APPLICATION STARTUP:                                                     │
│ ├─ Load factuality_model_rf.pkl      → RAM (22MB)                       │
│ ├─ Load factuality_vectorizer.pkl    → RAM (5MB)                        │
│ ├─ Load type_mapping.pkl             → RAM (1KB)                        │
│ ├─ Load spaCy 'en_core_web_md'       → RAM (50MB)                       │
│ └─ Ready for /predict requests       ✓                                   │
│                                                                           │
│ WHEN REQUEST ARRIVES:                                                    │
│ POST /predict                                                             │
│ {                                                                         │
│   "context": "Educational background text...",                           │
│   "question": "What is the main concept?",                               │
│   "answer": "The answer to verify..."                                    │
│ }                                                                         │
│         ↓                                                                 │
│ STEP 1: Load request data                                                │
│ ├─ context = "Educational background text..."                           │
│ ├─ question = "What is the main concept?"                               │
│ ├─ answer = "The answer to verify..."                                   │
│         ↓                                                                 │
│ STEP 2: Extract NLP Features (using spaCy)                              │
│ │                                                                         │
│ ├─ Process question with spaCy nlp()                                     │
│ │   └─ q_doc = nlp("What is the main concept?")                          │
│ │      ├─ Entities: [] (no named entities)                               │
│ │      ├─ POS tags: ['PRON', 'AUX', 'DET', 'ADJ', 'NOUN', 'PUNCT']      │
│ │      └─ Vectors: word embeddings for each token                       │
│ │                                                                         │
│ ├─ Process answer with spaCy nlp()                                       │
│ │   └─ a_doc = nlp("The answer to verify...")                            │
│ │      └─ Similar processing...                                          │
│ │                                                                         │
│ ├─ Process context with spaCy nlp()                                      │
│ │   └─ c_doc = nlp("Educational background text...")                    │
│ │      └─ Similar processing...                                          │
│ │                                                                         │
│ └─ Calculate 7 features:                                                 │
│    ├─ ent_overlap_qa = |entities_q ∩ entities_a| / |entities_q ∪ entities_a|
│    │                 = 0.00 / 1 = 0.00 (no shared entities)             │
│    ├─ ent_overlap_ac = similar calculation = X.XX                        │
│    ├─ pos_overlap    = shared POS tags / all POS tags = 0.XX            │
│    ├─ semantic_sim_qa = q_doc.similarity(a_doc) = 0.XX                  │
│    ├─ semantic_sim_ac = a_doc.similarity(c_doc) = 0.XX                  │
│    ├─ jaccard_qa     = shared tokens / all tokens = 0.XX                │
│    └─ neg_mismatch   = 1 if negation counts differ else 0 = 0/1         │
│                                                                           │
│    Result: nlp_features = [0.00, X.XX, 0.XX, 0.XX, 0.XX, 0.XX, 0/1]     │
│                           └──────────────────────────────────────┘       │
│                                    7 values                               │
│         ↓                                                                 │
│ STEP 3: Vectorize Text with TF-IDF                                       │
│ │                                                                         │
│ ├─ Combine texts:                                                        │
│ │   "What is the main concept? [Q] The answer to verify... [A] Educ..."  │
│ │                                                                         │
│ ├─ Apply vectorizer.transform()                                          │
│ │   └─ Each unique word/phrase gets a numerical value                   │
│ │      representing its importance (TF-IDF score)                        │
│ │                                                                         │
│ └─ Result: tfidf_vector = [0.0, 0.12, 0.08, 0.0, 0.15, ..., 0.0]        │
│                          └──────────────────────────────────────┘       │
│                                  5000 values                              │
│         ↓                                                                 │
│ STEP 4: Combine All Features                                             │
│ │                                                                         │
│ ├─ tfidf_vector    (5000 dims): [0.0, 0.12, 0.08, ...]                  │
│ ├─ nlp_features    (7 dims):    [0.00, X.XX, 0.XX, ...]                 │
│ │                                                                         │
│ └─ Hstack into single vector:                                            │
│    final_vector = [0.0, 0.12, 0.08, ..., 0.00, X.XX, 0.XX, ...]        │
│                   └────────── TF-IDF ──────────┐ NLP ──────┘             │
│                                        5007 total values                  │
│         ↓                                                                 │
│ STEP 5: Run Random Forest Prediction                                     │
│ │                                                                         │
│ ├─ Load model from memory:                                               │
│ │   rf_model = RandomForestClassifier(n_estimators=200)                  │
│ │                                                                         │
│ ├─ Pass 5007-dim vector through 200 decision trees                       │
│ │   ├─ Tree 1: "This looks like FACTUAL" (vote for class 0)            │
│ │   ├─ Tree 2: "This looks like FACTUAL" (vote for class 0)            │
│ │   ├─ Tree 3: "This looks like FACTUAL" (vote for class 0)            │
│ │   ├─ ...                                                               │
│ │   └─ Tree 200: "This looks like FACTUAL" (vote for class 0)          │
│ │                                                                         │
│ └─ Tally votes:                                                          │
│    ├─ Class 0 (factual):      184 votes                                  │
│    ├─ Class 1 (contradiction): 12 votes                                  │
│    ├─ Class 2 (irrelevant):    4 votes                                   │
│    │                           ────   total = 200                         │
│    └─ Winner: Class 0 (factual) with 184/200 = 92% confidence           │
│         ↓                                                                 │
│ STEP 6: Generate Response JSON                                           │
│ │                                                                         │
│ └─ Build output:                                                         │
│    {                                                                      │
│      "prediction": "factual",                                            │
│      "confidence": 0.92,                                                 │
│      "probabilities": {                                                  │
│        "factual": 0.92,        # 184/200                                 │
│        "contradiction": 0.06,  # 12/200                                  │
│        "irrelevant": 0.02      # 4/200                                   │
│      },                                                                   │
│      "feature_breakdown": {                                              │
│        "ent_overlap_qa": 0.00,                                           │
│        "ent_overlap_ac": 0.XX,                                           │
│        "pos_overlap": 0.XX,                                              │
│        "semantic_sim_qa": 0.XX,                                          │
│        "semantic_sim_ac": 0.XX,                                          │
│        "jaccard_qa": 0.XX,                                               │
│        "negation_mismatch": 0                                            │
│      }                                                                    │
│    }                                                                      │
│         ↓                                                                 │
│ RETURN to frontend (HTTP 200 OK)                                         │
│                                                                           │
│ Processing Time: ~200-500ms per request                                  │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘
                        ↓
            ┌───────────────────────┐
            │   RESPONSE JSON       │
            │   (sent over HTTP)    │
            └───────────┬───────────┘
                        ↓
┌──────────────────────────────────────────────────────────────────────────┐
│ 3. FRONTEND LAYER (frontend/src/App.jsx) - USER INTERFACE               │
│    [Running on port 5173 in browser]                                     │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│ RENDER INPUT FORM:                                                       │
│ ┌──────────────────────────────────────────────────────────────┐         │
│ │ Fact Check AI                                                 │         │
│ ├──────────────────────────────────────────────────────────────┤         │
│ │ Context:                                                      │         │
│ │ [TEXTAREA: "Paste reference document..."]                   │         │
│ │                                                               │         │
│ │ Question:             Generated Answer:                      │         │
│ │ [INPUT: "Question"] [INPUT: "Answer to check"]              │         │
│ │                                                               │         │
│ │             [CHECK FACTUALITY →]                             │         │
│ └──────────────────────────────────────────────────────────────┘         │
│                        ↓ (User clicks button)                            │
│ USER INPUTS DATA:                                                         │
│ ├─ context = "Educational background text..."                           │
│ ├─ question = "What is the main concept?"                               │
│ └─ answer = "The answer to verify..."                                   │
│         ↓                                                                 │
│ HANDLE CHECK FUNCTION:                                                   │
│ ├─ Validate: are all fields filled? ✓                                    │
│ ├─ setLoading(true) → show spinner                                       │
│ ├─ POST http://localhost:8000/predict                                    │
│ │   with { context, question, answer }                                   │
│ │                                                                         │
│ │   [WAITING FOR BACKEND RESPONSE...]                                    │
│ │                                                                         │
│ └─ Response received:                                                    │
│    {                                                                      │
│      "prediction": "factual",                                            │
│      "confidence": 0.92,                                                 │
│      "probabilities": {...},                                             │
│      "feature_breakdown": {...}                                          │
│    }                                                                      │
│         ↓                                                                 │
│ RENDER RESULT CARD:                                                      │
│ ┌──────────────────────────────────────────────────────────────┐         │
│ │                      ✓ FACTUAL                                │         │
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 92%        │         │
│ │                                                               │         │
│ │  Factual        92% │ Contradiction  6% │ Irrelevant  2%    │         │
│ │                                                               │         │
│ │ ┌──────────────── NLP Feature Analysis ──────────────┐       │         │
│ │ │ ent_overlap_qa:      0.000 (no shared entities)   │       │         │
│ │ │ ent_overlap_ac:      X.XX  (answer matches context)       │       │         │
│ │ │ pos_overlap:         0.XX  (grammar structures match)     │       │         │
│ │ │ semantic_sim_qa:     0.XX  (meaning similarity)           │       │         │
│ │ │ semantic_sim_ac:     0.XX  (answer reflects context)      │       │         │
│ │ │ jaccard_qa:          0.XX  (word overlap)                 │       │         │
│ │ │ negation_mismatch:   0     (no conflicting negations)     │       │         │
│ │ └─────────────────────────────────────────────────────┘       │         │
│ └──────────────────────────────────────────────────────────────┘         │
│                                                                           │
│ USER SEES:                                                               │
│ ✓ Clear decision: FACTUAL / CONTRADICTION / IRRELEVANT                  │
│ ✓ Confidence score: 92%                                                  │
│ ✓ Probability breakdown for all 3 classes                               │
│ ✓ Feature explanation (why the decision was made)                       │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Request-Response Timeline

```
User Opens Browser (t=0)
  |
  ├─→ [Frontend loads at localhost:5173]
  |   └─ React renders form (empty)
  |
  └─→ User fills form (15 seconds)
      context: "The Great Wall of China..."
      question: "How long is it?"
      answer: "13,000 miles"
      |
      └─→ User clicks "Check Factuality" (t=15s)
          |
          ├─→ Frontend: setLoading(true)
          |   Show spinner
          |
          └─→ POST HTTP REQUEST (t=15.05s)
              To: http://localhost:8000/predict
              Headers: Content-Type: application/json
              Body: {"context": "...", "question": "...", "answer": "..."}
              |
              ├─→ Backend receives (t=15.1s)
              |   |
              |   ├─→ Extract NLP features (t=15.1s - 15.15s)
              |   |   spaCy processes 3 documents
              |   |
              |   ├─→ Vectorize text (t=15.15s - 15.2s)
              |   |   TF-IDF transforms to 5000 dims
              |   |
              |   ├─→ Stack features (t=15.2s - 15.25s)  
              |   |   Combine TF-IDF + NLP = 5007 dims
              |   |
              |   ├─→ Random Forest prediction (t=15.25s - 15.3s)
              |   |   Run through 200 trees, tally votes
              |   |
              |   └─→ Build JSON response (t=15.3s - 15.32s)
              |       Prepare response with probabilities & breakdown
              |
              └─→ HTTP RESPONSE (t=15.32s)
                  Status: 200 OK
                  Body: {
                    "prediction": "factual",
                    "confidence": 0.92,
                    "probabilities": {...},
                    "feature_breakdown": {...}
                  }
                  |
                  ├─→ Frontend receives response (t=15.37s)
                  |   |
                  |   ├─→ Parse JSON response
                  |   ├─→ setResult(data)
                  |   ├─→ setLoading(false)
                  |   |
                  |   └─→ React re-renders with results card
                  |
                  └─→ User sees result (t=15.4s)
                      ✓ FACTUAL ✓
                      Confidence: 92%
                      [Detailed breakdown]

TOTAL LATENCY: ~400ms (0.4 seconds from click to result)
```

---

## Feature Importance Ranking

From Random Forest analysis on test data:

```
Top 10 Most Important Features for Classification:

1. semantic_sim_qa          9.9%  ████████████████████
   ↳ Semantic similarity between question and answer
   ↳ Highest importance: captures if answer addresses the question

2. pos_overlap             9.3%  ██████████████████
   ↳ Part-of-speech tag overlap
   ↳ Grammar structure consistency

3. semantic_sim_ac         7.7%  ████████████████
   ↳ Semantic similarity between answer and context
   ↳ Grounds answer in provided reference material

4. jaccard_qa              7.1%  ██████████████
   ↳ Token-level Jaccard similarity
   ↳ Measures vocabulary overlap

5. ent_overlap_ac          5.9%  ███████████
   ↳ Entity overlap between answer and context
   ↳ Named entities in context should appear in answer

6. ent_overlap_qa          4.9%  ██████████
   ↳ Entity overlap between question and answer
   ↳ Key entities from question should be in answer

7. neg_mismatch            2.1%  ████
   ↳ Negation consistency flag
   ↳ Detects contradictory negations

8-10. TF-IDF features      1.5%  ███
      ↳ Specific words/phrases that signal contradiction
      ↳ Context-specific vocabulary patterns

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Insight: Semantic similarity (sim_qa + sim_ac) = 17.6%
         Accounts for ~1/3 of model's decision logic
```

---

## Error Handling Flow

```
REQUEST ARRIVES
    ↓
[Is backend running?]
  ↙          ↘
YES          NO → Return: "Backend not found (connection refused)"
  ↓
[Do model files exist?]
  ↙          ↘
YES          NO → Attempt to retrain / Return error
  ↓
[Is spaCy model loaded?]
  ↙          ↘
YES          NO → Download + load model (15s delay)
  ↓
[Extract features]
  ↙          ↘
SUCCESS      ERROR (invalid text) → Return validation error
  ↓
[Vectorize text]
  ↙          ↘
SUCCESS      ERROR (OOM) → Return memory error
  ↓
[Run model]
  ↙          ↘
SUCCESS      ERROR (corrupt model) → Return model error
  ↓
✓ RETURN RESPONSE
```

---

**This flowchart shows the complete journey of data through your factual check system.**
