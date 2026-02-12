import React from 'react';
import './AnalysisReport.css';

const AnalysisReport = ({ analysisData, transcript, fillerWords }) => {
  let parsedData = null;

  try {
    parsedData = typeof analysisData === 'string' ? JSON.parse(analysisData) : analysisData;
  } catch (e) {
    console.error('Error parsing analysis data:', e);
  }

  if (!parsedData) {
    return (
      <div className="analysis-report">
        <h3>Analysis Results</h3>
        <div className="raw-analysis">
          <pre>{analysisData}</pre>
        </div>
      </div>
    );
  }

  const { overallScore, categories, strengths, improvements, feedback, recommendations } = parsedData;

  const getScoreColor = (score) => {
    if (score >= 80) return '#27ae60';
    if (score >= 60) return '#f39c12';
    return '#e74c3c';
  };

  const getScoreLabel = (score) => {
    if (score >= 90) return 'Excellent';
    if (score >= 80) return 'Very Good';
    if (score >= 70) return 'Good';
    if (score >= 60) return 'Fair';
    return 'Needs Improvement';
  };

  return (
    <div className="analysis-report">
      <div className="report-header">
        <h2>📊 Interview Analysis Report</h2>
        <p className="report-date">{new Date().toLocaleDateString('en-US', { 
          year: 'numeric', 
          month: 'long', 
          day: 'numeric' 
        })}</p>
      </div>

      {/* Overall Score Section */}
      <div className="overall-score-section">
        <div className="score-circle-container">
          <div className="score-circle" style={{ borderColor: getScoreColor(overallScore) }}>
            <div className="score-number">{overallScore}</div>
            <div className="score-label">{getScoreLabel(overallScore)}</div>
          </div>
        </div>
        <div className="score-description">
          <h3>Overall Performance</h3>
          <p>Your interview performance has been evaluated across multiple dimensions</p>
        </div>
      </div>

      {/* Category Breakdown */}
      {categories && (
        <div className="categories-section">
          <h3>📈 Performance Breakdown</h3>
          <div className="category-bars">
            {Object.entries(categories).map(([category, score]) => (
              <div key={category} className="category-item">
                <div className="category-header">
                  <span className="category-name">
                    {category.charAt(0).toUpperCase() + category.slice(1).replace(/([A-Z])/g, ' $1')}
                  </span>
                  <span className="category-score">{score}%</span>
                </div>
                <div className="progress-bar-container">
                  <div 
                    className="progress-bar-fill" 
                    style={{ 
                      width: `${score}%`,
                      backgroundColor: getScoreColor(score)
                    }}
                  >
                    <div className="progress-shine"></div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Strengths Section */}
      {strengths && strengths.length > 0 && (
        <div className="section strengths-section">
          <h3>✨ Key Strengths</h3>
          <ul className="strength-list">
            {strengths.map((strength, index) => (
              <li key={index} className="strength-item">
                <span className="icon">✓</span>
                <span>{strength}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Areas for Improvement */}
      {improvements && improvements.length > 0 && (
        <div className="section improvements-section">
          <h3>🎯 Areas for Improvement</h3>
          <ul className="improvement-list">
            {improvements.map((improvement, index) => (
              <li key={index} className="improvement-item">
                <span className="icon">→</span>
                <span>{improvement}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Detailed Feedback */}
      {feedback && (
        <div className="section feedback-section">
          <h3>💬 Detailed Feedback</h3>
          <div className="feedback-content">
            <p>{feedback}</p>
          </div>
        </div>
      )}

      {/* Recommendations */}
      {recommendations && recommendations.length > 0 && (
        <div className="section recommendations-section">
          <h3>🚀 Recommendations</h3>
          <ul className="recommendation-list">
            {recommendations.map((recommendation, index) => (
              <li key={index} className="recommendation-item">
                <span className="number">{index + 1}</span>
                <span>{recommendation}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Filler Words Section */}
      {fillerWords && (
        <div className="section filler-words-section">
          <h3>💬 Speech Analysis</h3>
          <div className="filler-summary">
            {fillerWords.wpm && (
              <div className="filler-stat">
                <div className="stat-value" style={{ 
                  color: fillerWords.wpm < 100 ? '#e74c3c' : 
                         fillerWords.wpm > 160 ? '#f39c12' : '#27ae60'
                }}>
                  {fillerWords.wpm}
                </div>
                <div className="stat-label">Words Per Minute</div>
                {fillerWords.pace && (
                  <div className="stat-sublabel">{fillerWords.pace} Pace</div>
                )}
              </div>
            )}
            {fillerWords.duration && (
              <div className="filler-stat">
                <div className="stat-value">{fillerWords.duration}s</div>
                <div className="stat-label">Speech Duration</div>
              </div>
            )}
            <div className="filler-stat">
              <div className="stat-value">{fillerWords.total}</div>
              <div className="stat-label">Total Filler Words</div>
            </div>
            <div className="filler-stat">
              <div className="stat-value">{fillerWords.wordCount}</div>
              <div className="stat-label">Total Words</div>
            </div>
            <div className="filler-stat">
              <div className="stat-value" style={{ 
                color: fillerWords.fillerPercentage > 5 ? '#e74c3c' : 
                       fillerWords.fillerPercentage > 3 ? '#f39c12' : '#27ae60'
              }}>
                {fillerWords.fillerPercentage}%
              </div>
              <div className="stat-label">Filler Percentage</div>
            </div>
          </div>
          
          {fillerWords.breakdown && Object.keys(fillerWords.breakdown).length > 0 && (
            <div className="filler-breakdown">
              <h4>Most Used Filler Words:</h4>
              <div className="filler-tags">
                {Object.entries(fillerWords.breakdown)
                  .sort(([,a], [,b]) => b - a)
                  .map(([word, count]) => (
                    <div key={word} className="filler-tag">
                      <span className="filler-word">{word}</span>
                      <span className="filler-count">{count}</span>
                    </div>
                  ))}
              </div>
              <div className="filler-tips">
                <p><strong>💡 Tips:</strong></p>
                <ul>
                  <li><strong>Speaking Pace:</strong> Ideal range is 120-150 WPM for clear communication</li>
                  <li><strong>Filler Words:</strong> Aim for less than 3%. Practice pausing instead of using fillers</li>
                  <li><strong>Awareness:</strong> Identify your most common fillers and consciously work to reduce them</li>
                </ul>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Transcript Section */}
      {transcript && (
        <div className="section transcript-section">
          <h3>📝 Interview Transcript</h3>
          <div className="transcript-content">
            {transcript}
          </div>
        </div>
      )}
    </div>
  );
};

export default AnalysisReport;
