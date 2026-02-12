import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useNavigate } from 'react-router-dom';
import VideoRecorder from './components/VideoRecorder';
import VideoUploader from './components/VideoUploader';
import Login from './components/Login';
import Register from './components/Register';
import { getToken, removeToken } from './auth';
import './App.css';

function Home({ user, setUser }) {
  const [activeTab, setActiveTab] = useState('recorder');

  return (
    <>
      <header className="app-header">
        <h1>Interview Analyzer</h1>
        <p>Record or upload your interview video for AI-powered analysis</p>
      </header>

      <div className="tabs-wrapper">
        <div className="tabs">
          <button
            className={`tab-button ${activeTab === 'recorder' ? 'active' : ''}`}
            onClick={() => setActiveTab('recorder')}
          >
            📹 Record Interview
          </button>
          <button
            className={`tab-button ${activeTab === 'uploader' ? 'active' : ''}`}
            onClick={() => setActiveTab('uploader')}
          >
            📤 Upload Video
          </button>
        </div>

        <div className="auth-right">
          {user ? (
            <>
              <span className="signed-in">Signed in</span>
              <button className="btn btn-ghost" onClick={() => { removeToken(); setUser(null); }}>Logout</button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost">Login</Link>
              <Link to="/register" className="btn btn-ghost">Register</Link>
            </>
          )}
        </div>
      </div>

      <div className="tab-content">
        {activeTab === 'recorder' && <VideoRecorder />}
        {activeTab === 'uploader' && <VideoUploader />}
      </div>

      <footer className="app-footer">
        <p>Powered by OpenAI | Interview Analyzer v1.0</p>
      </footer>
    </>
  );
}

function LoginPage({ setUser }) {
  const navigate = useNavigate();
  return (
    <div className="auth-page">
      <button className="back-link" onClick={() => navigate(-1)}>← Back</button>
      <Login onLogin={(username) => { setUser(username); navigate('/'); }} />
    </div>
  );
}

function RegisterPage({ setUser }) {
  const navigate = useNavigate();
  return (
    <div className="auth-page">
      <button className="back-link" onClick={() => navigate(-1)}>← Back</button>
      <Register onRegister={(username) => { setUser(username); navigate('/'); }} />
    </div>
  );
}

function App() {
  const [user, setUser] = useState(null);

  useEffect(() => {
    const token = getToken();
    if (token) setUser('authenticated');
  }, []);

  return (
    <Router>
      <div className="app-container">
        <Routes>
          <Route path="/login" element={<LoginPage setUser={setUser} />} />
          <Route path="/register" element={<RegisterPage setUser={setUser} />} />
          <Route path="/" element={<Home user={user} setUser={setUser} />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
