# Interview Analyzer - Quick Start Guide

## Step 1: Add Your OpenAI API Key

```bash
# Backend directory
cd backend
cp .env.example .env
```

Edit `backend/.env` and replace with your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

## Step 2: Start the Backend Server

```bash
# From the backend directory
source venv/bin/activate
python app.py
```

You should see:
```
Running on http://127.0.0.1:5000
```

## Step 3: Start the Frontend (in a new terminal)

```bash
cd frontend
npm start
```

The app will open at `http://localhost:3000`

## Step 4: Use the Application

### Record an Interview
1. Click "📹 Record Interview" tab
2. Click "Start Recording"
3. Speak your interview responses
4. Click "Stop Recording"
5. Click "Upload & Analyze"

### Upload a Video
1. Click "📤 Upload Video" tab
2. Click "Choose Video File"
3. Select your video (MP4, AVI, MOV, MKV, or WebM)
4. Click "Upload & Analyze"

## Expected Output

After analysis completes, you'll see:

**Transcript**: The full transcription of what was said

**Analysis**: JSON format including:
- Overall Performance Score (0-100)
- Key Strengths (3-5 points)
- Areas for Improvement (3-5 points)
- Detailed Feedback
- Specific Recommendations

## Troubleshooting

### Port Already in Use
If port 5000 is taken:
```python
# Edit backend/app.py, change:
app.run(debug=True, port=5001)  # Use a different port
```

### Missing API Key
```
Error: Invalid API Key
```
- Get key from: https://platform.openai.com/api-keys
- Set it in `backend/.env`

### No Camera/Microphone Access
- Check browser permissions
- Refresh the page
- Try a different browser (Chrome/Firefox recommended)

### Video Upload Fails
- Check file format (must be MP4, AVI, MOV, MKV, or WebM)
- Check file size (max 500MB)
- Try uploading from same machine

## Required Dependencies

### Backend
- Python 3.8+
- Flask
- OpenAI API access

### Frontend
- Node.js 14+
- Modern browser with webcam support

## Stop the Servers

**Backend**: Press `Ctrl+C` in the terminal

**Frontend**: Press `Ctrl+C` in the terminal

---

For issues, check the backend console and browser console (F12) for error messages.
