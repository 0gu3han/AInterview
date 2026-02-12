import React, { useState } from 'react';
import axios from 'axios';
import { authHeader } from '../auth';
import AnalysisReport from './AnalysisReport';
import './VideoUploader.css';

const VideoUploader = () => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [fillerWords, setFillerWords] = useState(null);
  const [error, setError] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      const allowedFormats = ['video/mp4', 'video/avi', 'video/quicktime', 'video/x-matroska', 'video/webm'];
      if (allowedFormats.includes(file.type) || file.name.endsWith('.mp4') || file.name.endsWith('.avi') || file.name.endsWith('.mov') || file.name.endsWith('.mkv') || file.name.endsWith('.webm')) {
        setSelectedFile(file);
        setError(null);
      } else {
        setError('Please select a valid video file (MP4, AVI, MOV, MKV, WebM)');
        setSelectedFile(null);
      }
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Please select a video file');
      return;
    }

    try {
      setIsAnalyzing(true);
      setError(null);

      const formData = new FormData();
      formData.append('video', selectedFile);

      const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5001';
      const response = await axios.post(
        `${API_URL}/api/upload-video`,
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
            ...authHeader(),
          },
          timeout: 300000,
          onUploadProgress: (progressEvent) => {
            const percentComplete = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(percentComplete);
          },
        }
      );

      setTranscript(response.data.transcript);
      setAnalysis(response.data.analysis);
      setFillerWords(response.data.fillerWords);
      setSelectedFile(null);
      setUploadProgress(0);
    } catch (err) {
      const errorMsg = err.response?.data?.error || err.message || 'Failed to analyze video';
      console.error('Full error:', err);
      setError('Failed to analyze video: ' + errorMsg);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const resetUploader = () => {
    setSelectedFile(null);
    setAnalysis(null);
    setTranscript(null);
    setFillerWords(null);
    setError(null);
    setUploadProgress(0);
  };

  return (
    <div className="video-uploader-container">
      <h2>Video Uploader</h2>

      {error && <div className="error-message">{error}</div>}

      <div className="uploader-section">
        <div className="file-input-wrapper">
          <input
            type="file"
            accept="video/*"
            onChange={handleFileSelect}
            disabled={isAnalyzing}
            className="file-input"
            id="video-input"
          />
          <label htmlFor="video-input" className="file-label">
            Choose Video File
          </label>
        </div>

        {selectedFile && (
          <div className="file-info">
            <p><strong>Selected:</strong> {selectedFile.name}</p>
            <p><strong>Size:</strong> {(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
          </div>
        )}

        <div className="button-group">
          <button
            onClick={handleUpload}
            className="btn btn-success"
            disabled={!selectedFile || isAnalyzing}
          >
            {isAnalyzing ? `Analyzing... ${uploadProgress}%` : 'Upload & Analyze'}
          </button>

          {selectedFile && (
            <button
              onClick={() => setSelectedFile(null)}
              className="btn btn-secondary"
              disabled={isAnalyzing}
            >
              Clear Selection
            </button>
          )}
        </div>

        {uploadProgress > 0 && uploadProgress < 100 && (
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${uploadProgress}%` }}
            ></div>
          </div>
        )}
      </div>

      {(transcript || analysis) && (
        <AnalysisReport analysisData={analysis} transcript={transcript} fillerWords={fillerWords} />
      )}

      {(transcript || analysis) && (
        <div className="action-buttons">
          <button
            onClick={resetUploader}
            className="btn btn-primary"
          >
            Analyze Another Video
          </button>
        </div>
      )}
    </div>
  );
};

export default VideoUploader;
