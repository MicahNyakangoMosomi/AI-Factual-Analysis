import React, { useState } from 'react';
import { Search, Send, AlertCircle, CheckCircle2, Info, ArrowRight } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API_URL = 'http://localhost:8000';

function App() {
  const [context, setContext] = useState('');
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleCheck = async () => {
    if (!context || !question || !answer) return;

    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const response = await axios.post(`${API_URL}/predict`, {
        context,
        question,
        answer
      });
      setResult(response.data);
    } catch (err) {
      console.error(err);
      setError('Failed to get prediction. Ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const getResultIcon = (label) => {
    switch (label) {
      case 'factual': return <CheckCircle2 className="w-12 h-12 text-emerald-400" />;
      case 'contradiction': return <AlertCircle className="w-12 h-12 text-red-400" />;
      case 'irrelevant': return <Info className="w-12 h-12 text-amber-400" />;
      default: return null;
    }
  };

  return (
    <div className="container">
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-card"
      >
        <h1>Fact Check AI</h1>
        <p className="subtitle">Verify pedagogical content factuality with deep NLP analysis</p>

        <div className="input-grid">
          <div className="input-group full-width">
            <label>Context</label>
            <textarea
              placeholder="Paste the reference document content here..."
              value={context}
              onChange={(e) => setContext(e.target.value)}
            />
          </div>

          <div className="input-group">
            <label>Question</label>
            <input
              type="text"
              placeholder="The question asked..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
          </div>

          <div className="input-group">
            <label>Generated Answer</label>
            <input
              type="text"
              placeholder="The AI generated answer to check..."
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
            />
          </div>
        </div>

        <button
          className="btn-primary"
          onClick={handleCheck}
          disabled={loading || !context || !question || !answer}
        >
          {loading ? (
            <div className="loading-spinner" />
          ) : (
            <>
              Check Factuality <Send className="w-5 h-5" />
            </>
          )}
        </button>

        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="error-message"
              style={{ color: '#ef4444', marginTop: '1rem', textAlign: 'center' }}
            >
              {error}
            </motion.div>
          )}

          {result && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className={`result-card ${result.prediction}-bg`}
            >
              <div className="flex justify-center mb-4">
                {getResultIcon(result.prediction)}
              </div>
              <div className="result-label">Pedagogical Analysis</div>
              <div className={`result-value ${result.prediction}`}>
                {result.prediction.toUpperCase()}
              </div>

              <div className="confidence-section">
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.25rem' }}>
                  <span style={{ fontSize: '0.8rem', opacity: 0.7 }}>Confidence</span>
                  <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{(result.confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="confidence-bar-bg">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${result.confidence * 100}%` }}
                    className={`confidence-bar-fill ${result.prediction}-fill`}
                  />
                </div>
              </div>

              <div style={{ marginTop: '1.5rem', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
                {Object.entries(result.probabilities).map(([key, value]) => (
                  <div key={key} style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: '0.7rem', opacity: 0.6, textTransform: 'capitalize' }}>{key}</div>
                    <div style={{ fontSize: '1rem', fontWeight: 700 }}>{(value * 100).toFixed(0)}%</div>
                  </div>
                ))}
              </div>

              {result.feature_breakdown && (
                <div style={{ marginTop: '2rem', padding: '1rem', backgroundColor: 'rgba(255,255,255,0.05)', borderRadius: '0.5rem' }}>
                  <div style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: '0.75rem' }}>NLP Feature Analysis</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.75rem', fontSize: '0.75rem' }}>
                    {Object.entries(result.feature_breakdown).map(([feature, value]) => (
                      <div key={feature} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ opacity: 0.7, textTransform: 'uppercase' }}>{feature}</span>
                        <span style={{ fontWeight: 600, backgroundColor: 'rgba(255,255,255,0.1)', padding: '0.25rem 0.5rem', borderRadius: '0.25rem' }}>
                          {typeof value === 'number' ? value.toFixed(3) : value}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      <footer style={{ marginTop: '2rem', textAlign: 'center', opacity: 0.5, fontSize: '0.8rem' }}>
        Built By Micah Mosomi • NLP Powered Analysis
      </footer>
    </div>
  );
}

export default App;
