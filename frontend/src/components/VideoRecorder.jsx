import React, { useState, useRef } from 'react';
import axios from 'axios';
import { authHeader } from '../auth';
import AnalysisReport from './AnalysisReport';
import './VideoRecorder.css';

const VideoRecorder = () => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);

  const [isRecording, setIsRecording] = useState(false);
  const [recordedVideo, setRecordedVideo] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [fillerWords, setFillerWords] = useState(null);
  const [error, setError] = useState(null);

  const startRecording = async () => {
    try {
      setError(null);
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: true,
      });

      streamRef.current = stream;
      videoRef.current.srcObject = stream;

      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'video/webm' });
        const videoUrl = URL.createObjectURL(blob);
        setRecordedVideo(videoUrl);
        setRecordedVideo(blob);
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch (err) {
      setError('Failed to access camera/microphone: ' + err.message);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      streamRef.current.getTracks().forEach((track) => track.stop());
      setIsRecording(false);
    }
  };

  const uploadRecordedVideo = async () => {
    if (!recordedVideo) {
      setError('No video to upload');
      return;
    }

    try {
      setIsAnalyzing(true);
      setError(null);

      const formData = new FormData();
      formData.append('video', recordedVideo, 'recorded-video.webm');

      const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5001';
      const response = await axios.post(
        `${API_URL}/api/upload-video`,
        formData,
        { 
          headers: {
            'Content-Type': 'multipart/form-data',
            ...authHeader(),
          },
        }
      );

      setTranscript(response.data.transcript);
      setAnalysis(response.data.analysis);
      setFillerWords(response.data.fillerWords);
    } catch (err) {
      setError('Failed to analyze video: ' + err.message);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const resetRecorder = () => {
    setRecordedVideo(null);
    setAnalysis(null);
    setTranscript(null);
    setFillerWords(null);
    setError(null);
    chunksRef.current = [];
  };

  return (
    <div className="video-recorder-container">
      <h2>Video Recorder</h2>

      {error && <div className="error-message">{error}</div>}

      <div className="recorder-section">
        <video
          ref={videoRef}
          autoPlay
          muted
          playsInline
          className="video-preview"
        />

        <div className="button-group">
          {!isRecording ? (
            <button
              onClick={startRecording}
              className="btn btn-primary"
              disabled={isAnalyzing}
            >
              Start Recording
            </button>
          ) : (
            <button
              onClick={stopRecording}
              className="btn btn-danger"
            >
              Stop Recording
            </button>
          )}
        </div>
      </div>

      {recordedVideo && (
        <div className="recorded-section">
          <h3>Recorded Video</h3>
          <button
            onClick={uploadRecordedVideo}
            className="btn btn-success"
            disabled={isAnalyzing}
          >
            {isAnalyzing ? 'Analyzing...' : 'Upload & Analyze'}
          </button>
          <button
            onClick={resetRecorder}
            className="btn btn-secondary"
            disabled={isAnalyzing}
          >
            Record Again
          </button>
        </div>
      )}

      {(transcript || analysis) && (
        <AnalysisReport analysisData={analysis} transcript={transcript} fillerWords={fillerWords} />
      )}

      {(transcript || analysis) && (
        <div className="action-buttons">
          <button
            onClick={resetRecorder}
            className="btn btn-primary"
          >
            Record Another Interview
          </button>
        </div>
      )}

      <canvas ref={canvasRef} style={{ display: 'none' }} />
    </div>
  );
};

export default VideoRecorder;
