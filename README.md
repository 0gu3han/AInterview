# Interview Analyzer

A full-stack web application for analyzing interview videos using AI. Record or upload interview videos, get automatic transcription, and receive detailed feedback using OpenAI's GPT and Whisper APIs.

## Features

- 📹 **Video Recording**: Record interviews directly from your browser using your webcam
- 📤 **Video Upload**: Upload pre-recorded interview videos
- 🎙️ **Automatic Transcription**: Convert video audio to text using OpenAI Whisper API
- 🤖 **AI Analysis**: Get comprehensive interview analysis including:
  - Overall performance score
  - Key strengths identification
  - Areas for improvement
  - Detailed feedback
  - Specific recommendations

## Project Structure

```
interview-analyzer/
├── backend/              # Flask REST API
│   ├── app.py           # Main Flask application
│   ├── requirements.txt  # Python dependencies
│   └── .env.example      # Environment variables template
├── frontend/            # React web application
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── App.jsx       # Main App component
│   │   ├── App.css       # Global styles
│   │   └── index.jsx     # Entry point
│   ├── public/
│   │   └── index.html    # HTML template
│   ├── package.json      # Node dependencies
│   └── .gitignore
└── README.md
```

## Prerequisites

- **Python 3.8+**: For the Flask backend
- **Node.js 14+**: For the React frontend
- **OpenAI API Key**: Get one from https://platform.openai.com/api-keys
- **npm or yarn**: Package manager for Node.js

## Installation & Setup

### 1. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Add your OpenAI API key to .env
# OPENAI_API_KEY=your_api_key_here
```

### 2. Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Create .env file (if needed)
# Note: Backend URL is hardcoded to http://localhost:5000
```

## Running the Application

### Start Backend Server

```bash
cd backend
source venv/bin/activate  # Activate virtual environment
python app.py
```

The Flask server will start on `http://localhost:5000`

### Start Frontend Development Server

In a new terminal:

```bash
cd frontend
npm start
```

The React app will open at `http://localhost:3000`

## API Endpoints

### Health Check
- **GET** `/api/health`
  - Returns: `{ "status": "healthy" }`

### Upload and Analyze Video
- **POST** `/api/upload-video`
  - **Content-Type**: `multipart/form-data`
  - **Form Data**: `video` (file)
  - **Returns**:
    ```json
    {
      "success": true,
      "transcript": "transcribed text...",
      "analysis": "detailed analysis..."
    }
    ```

### Analyze Transcript
- **POST** `/api/analyze-transcript`
  - **Content-Type**: `application/json`
  - **Body**: `{ "transcript": "interview text..." }`
  - **Returns**:
    ```json
    {
      "success": true,
      "analysis": "detailed analysis..."
    }
    ```

## Configuration

### Backend Environment Variables

Create a `.env` file in the `backend/` directory:

```
OPENAI_API_KEY=your_openai_api_key_here
FLASK_ENV=development
```

### Frontend Configuration

The frontend is configured to connect to:
- Backend API: `http://localhost:5000`

To change the API URL, modify the axios base URL in the components.

## Supported Video Formats

- MP4 (.mp4)
- AVI (.avi)
- MOV (.mov)
- MKV (.mkv)
- WebM (.webm)

## Maximum File Size

- 500MB per file

## Technologies Used

### Backend
- **Flask**: Web framework
- **Flask-CORS**: Cross-Origin Resource Sharing
- **OpenAI API**: Transcription and analysis
- **MoviePy**: Video processing
- **python-dotenv**: Environment variables

### Frontend
- **React**: UI framework
- **Axios**: HTTP client
- **CSS3**: Styling

## Development

### Adding New Features

1. **Backend**: Add new routes in `app.py`
2. **Frontend**: Add new components in `src/components/`
3. **Styling**: Update corresponding CSS files

### Error Handling

Both frontend and backend include comprehensive error handling:
- File validation
- Size limits
- Network error management
- User-friendly error messages

## Troubleshooting

### CORS Errors
- Ensure Flask backend is running on `http://localhost:5000`
- Check CORS settings in `app.py`

### Video Upload Issues
- Verify file format is supported
- Check file size (max 500MB)
- Ensure proper permissions for temp directory

### Transcription Failures
- Verify OpenAI API key is valid
- Check audio quality in video
- Ensure sufficient API credits

### Connection Refused
- Backend not running? Start it with `python app.py`
- Frontend trying to reach wrong address? Check `VideoUploader.jsx`

## Future Enhancements

- [ ] User authentication and profiles
- [ ] Interview history and analytics
- [ ] Multiple language support
- [ ] Custom scoring criteria
- [ ] Export reports as PDF
- [ ] Real-time transcription during recording
- [ ] Interview templates and question banks
- [ ] Comparative analysis between interviews

## License

MIT License

## Support

For issues, questions, or suggestions, please create an issue in the repository.

---

**Note**: This application requires valid OpenAI API credentials. API usage will incur costs based on OpenAI's pricing model.
