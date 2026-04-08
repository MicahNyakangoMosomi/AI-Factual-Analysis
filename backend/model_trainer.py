import pandas as pd
import numpy as np
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import pickle
import os

# Load spaCy
nlp = spacy.load('en_core_web_md')

def extract_nlp_features(row):
    q_doc = nlp(str(row['question']))
    a_doc = nlp(str(row['answer']))
    c_doc = nlp(str(row['context']))
    
    # 1. Entity overlap
    entities_q = set(ent.text.lower() for ent in q_doc.ents) 
    entities_a = set(ent.text.lower() for ent in a_doc.ents)
    entities_c = set(ent.text.lower() for ent in c_doc.ents)
    ent_overlap_qa = len(entities_q.intersection(entities_a)) / max(len(entities_q.union(entities_a)), 1)
    ent_overlap_ac = len(entities_a.intersection(entities_c)) / max(len(entities_a.union(entities_c)), 1)
    
    # 2. POS overlap
    pos_q = set(token.pos_ for token in q_doc)
    pos_a = set(token.pos_ for token in a_doc)
    pos_overlap = len(pos_q.intersection(pos_a)) / max(len(pos_q.union(pos_a)), 1)
    
    # 3. Semantic similarity
    sim_qa = q_doc.similarity(a_doc) if len(q_doc) > 0 and len(a_doc) > 0 else 0.0
    sim_ac = a_doc.similarity(c_doc) if len(a_doc) > 0 and len(c_doc) > 0 else 0.0
    
    # 4. Lexical Jaccard
    tokens_q = set(q_doc.text.lower().split())
    tokens_a = set(a_doc.text.lower().split())
    jaccard_qa = len(tokens_q.intersection(tokens_a)) / max(len(tokens_q.union(tokens_a)), 1)
    
    # 5. Negation mismatch
    neg_words = {'no', 'not', 'never', 'none', 'nothing', 'neither'}
    neg_q = sum(1 for token in q_doc if token.lower_ in neg_words)
    neg_a = sum(1 for token in a_doc if token.lower_ in neg_words)
    neg_mismatch = 1 if abs(neg_q - neg_a) > 0 else 0
    
    return [ent_overlap_qa, ent_overlap_ac, pos_overlap, sim_qa, sim_ac, jaccard_qa, neg_mismatch]

def train_model():
    print("Loading data...")
    # Use full path for data
    data_path = 'data/factual_check_train_data.json'
    if not os.path.exists(data_path):
        print(f"Data not found at {data_path}")
        return

    df = pd.read_json(data_path)
    
    # Use a subset to speed up for UI demo (e.g., 2000 samples)
    df = df.sample(min(2000, len(df)), random_state=42)
    
    print("Extracting NLP features...")
    nlp_features = np.array([extract_nlp_features(row) for _, row in df.iterrows()])
    
    print("Vectorizing text...")
    df['text'] = (df['question'].fillna('') + ' [Q] ' + 
                  df['answer'].fillna('') + ' [A] ' + 
                  df['context'].fillna(''))
    
    vectorizer = TfidfVectorizer(max_features=2000, ngram_range=(1,2), stop_words='english')
    X_text = vectorizer.fit_transform(df['text']).toarray()
    
    X = np.hstack([X_text, nlp_features])
    
    type_mapping = {'factual': 0, 'contradiction': 1, 'irrelevant': 2}
    y = df['type'].str.strip().str.lower().map(type_mapping).fillna(0).values
    
    print("Training Random Forest model...")
    rf_model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    rf_model.fit(X, y)
    
    print("Saving artifacts...")
    os.makedirs('backend/models', exist_ok=True)
    with open('backend/models/factuality_model_rf.pkl', 'wb') as f:
        pickle.dump(rf_model, f)
    with open('backend/models/factuality_vectorizer.pkl', 'wb') as f:
        pickle.dump(vectorizer, f)
    with open('backend/models/type_mapping.pkl', 'wb') as f:
        pickle.dump(type_mapping, f)
    
    print("Model training complete!")

if __name__ == "__main__":
    train_model()
