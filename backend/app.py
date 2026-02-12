from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv
from openai import OpenAI
from werkzeug.utils import secure_filename
import tempfile
import sys
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*", "allow_headers": ["Content-Type", "Authorization"], "methods": ["GET", "POST", "OPTIONS"]}}, supports_credentials=True)

# Configuration
UPLOAD_FOLDER = tempfile.gettempdir()
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'mp3', 'wav', 'm4a'}
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Initialize OpenAI
api_key = os.getenv('OPENAI_API_KEY')
if not api_key:
    print("ERROR: OPENAI_API_KEY not found in environment variables!", file=sys.stderr)
    print("Please set OPENAI_API_KEY in backend/.env file", file=sys.stderr)
else:
    print(f"OpenAI API Key loaded: {api_key[:20]}...", file=sys.stderr)

client = OpenAI(api_key=api_key)

# App secret for signing tokens (use env or fallback)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', api_key or 'dev-secret')
serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])


# --- Simple user database (SQLite) ---
DB_PATH = os.path.join(os.path.dirname(__file__), 'users.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        '''CREATE TABLE IF NOT EXISTS users (
           id INTEGER PRIMARY KEY AUTOINCREMENT,
           username TEXT UNIQUE NOT NULL,
           password_hash TEXT NOT NULL
        )'''
    )
    conn.commit()
    conn.close()

init_db()

def create_user(username, password):
    pw_hash = generate_password_hash(password)
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (username, pw_hash))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def get_user_by_username(username):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('SELECT id, username, password_hash FROM users WHERE username = ?', (username,))
    row = cur.fetchone()
    conn.close()
    if row:
        return {'id': row[0], 'username': row[1], 'password_hash': row[2]}
    return None

def generate_token(username):
    return serializer.dumps({'username': username})

def verify_token(token, max_age=60*60*24):
    try:
        data = serializer.loads(token, max_age=max_age)
        return data.get('username')
    except SignatureExpired:
        return None
    except BadSignature:
        return None


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_audio_from_video(video_path):
    try:
        print(f"Processing video file: {video_path}", file=sys.stderr)
        file_ext = os.path.splitext(video_path)[1].lower()
        
        # If it's already an audio format, use it directly
        if file_ext in ['.mp3', '.wav', '.m4a']:
            print(f"File is already audio format, skipping extraction", file=sys.stderr)
            return video_path
        
        # For video files, try to extract audio
        try:
            from moviepy.editor import VideoFileClip
            print("Attempting to extract audio with moviepy...", file=sys.stderr)
            video = VideoFileClip(video_path)
            audio_path = os.path.join(UPLOAD_FOLDER, 'temp_audio.mp3')
            video.audio.write_audiofile(audio_path, verbose=False, logger=None, codec='mp3')
            video.close()
            print(f"Audio extraction successful", file=sys.stderr)
            return audio_path
        except Exception as e:
            print(f"MoviePy failed: {str(e)}, trying to use file directly as audio", file=sys.stderr)
            # If moviepy fails, return the original file and let OpenAI try to handle it
            return video_path
    except Exception as e:
        print(f"Error in extract_audio_from_video: {str(e)}", file=sys.stderr)
        raise Exception(f"Error extracting audio: {str(e)}")

def transcribe_audio(audio_path):
    try:
        print(f"Transcribing: {audio_path}", file=sys.stderr)
        with open(audio_path, 'rb') as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json"
            )
        
        # Extract text and duration
        text = transcript.text
        duration = transcript.duration if hasattr(transcript, 'duration') else None
        
        print(f"Duration: {duration} seconds", file=sys.stderr)
        return {'text': text, 'duration': duration}
    except Exception as e:
        print(f"Transcription error: {str(e)}", file=sys.stderr)
        raise Exception(f"Error transcribing audio: {str(e)}")

def count_filler_words(transcript, duration=None):
    import re
    
    # Common filler words and phrases
    filler_words = {
        'um': 0, 'uh': 0, 'you know': 0, 'so': 0,
        'basically': 0, 'actually': 0, 'literally': 0, 'kind of': 0,}
    filler_words_tr = {
        'ii': 0, 'hmm': 0, 'you know': 0, 'so': 0,
        'basically': 0, 'actually': 0, 'literally': 0, 'kind of': 0,}
    
    # Convert to lowercase for matching
    text_lower = transcript.lower()
    
    # Count each filler word/phrase
    for filler in filler_words.keys():
        # Use word boundaries to avoid partial matches
        pattern = r'\b' + re.escape(filler) + r'\b'
        matches = re.findall(pattern, text_lower)
        filler_words[filler] = len(matches)
    
    # Calculate total and filter out zeros
    total_fillers = sum(filler_words.values())
    non_zero_fillers = {k: v for k, v in filler_words.items() if v > 0}
    
    # Calculate word count
    word_count = len(transcript.split())
    
    # Calculate WPM if duration is available
    wpm = None
    pace = None
    if duration > 0:
        minutes = duration / 60
        wpm = round(word_count / minutes)
        
        # Classify speaking pace
        if wpm < 100:
            pace = 'Slow'
        elif wpm < 140:
            pace = 'Normal'
        elif wpm < 160:
            pace = 'Fast'
        else:
            pace = 'Very Fast'
    
    result = {
        'total': total_fillers,
        'breakdown': non_zero_fillers,
        'wordCount': word_count,
        'fillerPercentage': round((total_fillers / word_count * 100), 2) if word_count > 0 else 0
    }
    
    # Add WPM data if available
    if duration:
        result['duration'] = round(duration, 1)
        result['wpm'] = wpm
        result['pace'] = pace
    
    return result

def analyze_interview(transcript):
    """Analyze interview using GPT-4o-mini"""
    try:
        print(f"Analyzing transcript (length: {len(transcript)})", file=sys.stderr)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert interview analyst with years of experience evaluating candidates. Analyze the interview transcript carefully and provide an honest, detailed, and ruthless but be objective assessment.

IMPORTANT: 
- Base ALL scores on the ACTUAL content of the transcript
- Do NOT use example numbers - calculate real scores based on what you observe
- Be critical and fair - scores should reflect actual performance
- Consider: clarity, depth of answers, confidence, technical accuracy, communication skills

Return ONLY valid JSON in this exact format (replace ALL values with your actual analysis):
{
  "overallScore": [calculate 0-100 based on overall performance],
  "categories": {
    "communication": [0-100: clarity, articulation, structure of responses],
    "technicalKnowledge": [0-100: depth and accuracy of technical content],
    "problemSolving": [0-100: analytical thinking and approach],
    "confidence": [0-100: assuredness, hesitation level, conviction],
    "clarity": [0-100: how clearly ideas are expressed]
  },
  "strengths": [
    "List 3-5 specific strengths observed in THIS transcript",
    "Be specific to what was actually said"
  ],
  "improvements": [
    "List 2-4 specific areas for improvement",
    "Base on actual weaknesses in the responses"
  ],
  "feedback": "Write 3-5 sentences of detailed feedback about the candidate's performance. Reference specific things they said or how they answered. Be constructive and honest.",
  "recommendations": [
    "Provide 2-4 actionable recommendations",
    "Make them specific to the candidate's performance"
  ]
}

Analyze the transcript objectively. If the candidate performed poorly, give low scores. If they performed well, give high scores. Be realistic."""
                },
                {
                    "role": "user",
                    "content": f"Analyze this interview transcript and provide realistic scores based on the actual content:\n\n{transcript}"
                }
            ],
            temperature=0.3,
            max_tokens=2000,
            response_format={"type": "json_object"}
        )
        
        return response.choices[0].message.content
    except Exception as e:
        print(f"Analysis error: {str(e)}", file=sys.stderr)
        raise Exception(f"Error analyzing interview: {str(e)}")

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy'}), 200


@app.route('/api/register', methods=['POST'])
def register():
    """Register a new user. Expects JSON: {"username": "...", "password": "..."} """
    try:
        data = request.get_json()
        if not data or 'username' not in data or 'password' not in data:
            return jsonify({'error': 'username and password required'}), 400

        username = data['username'].strip()
        password = data['password']

        if len(username) < 3 or len(password) < 6:
            return jsonify({'error': 'username or password too short'}), 400

        created = create_user(username, password)
        if not created:
            return jsonify({'error': 'username already exists'}), 409

        token = generate_token(username)
        return jsonify({'success': True, 'token': token}), 201
    except Exception as e:
        print(f"ERROR in register: {str(e)}", file=sys.stderr)
        return jsonify({'error': str(e)}), 500


@app.route('/api/login', methods=['POST'])
def login():
    """Login user. Expects JSON: {"username": "...", "password": "..."} """
    try:
        data = request.get_json()
        if not data or 'username' not in data or 'password' not in data:
            return jsonify({'error': 'username and password required'}), 400

        username = data['username']
        password = data['password']

        user = get_user_by_username(username)
        if not user:
            return jsonify({'error': 'invalid credentials'}), 401

        if not check_password_hash(user['password_hash'], password):
            return jsonify({'error': 'invalid credentials'}), 401

        token = generate_token(username)
        return jsonify({'success': True, 'token': token}), 200
    except Exception as e:
        print(f"ERROR in login: {str(e)}", file=sys.stderr)
        return jsonify({'error': str(e)}), 500


@app.route('/api/me', methods=['GET'])
def me():
    """Return the username for a valid token supplied in Authorization header"""
    auth = request.headers.get('Authorization', '')
    if not auth.startswith('Bearer '):
        return jsonify({'error': 'missing token'}), 401
    token = auth.split(' ', 1)[1]
    username = verify_token(token)
    if not username:
        return jsonify({'error': 'invalid or expired token'}), 401
    return jsonify({'success': True, 'username': username}), 200

@app.route('/api/upload-video', methods=['POST', 'OPTIONS'])
def upload_video():
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        print("=== NEW UPLOAD REQUEST ===", file=sys.stderr)
        
        # Check if video file is in request
        if 'video' not in request.files:
            print("ERROR: No video file in request", file=sys.stderr)
            return jsonify({'error': 'No video file provided'}), 400
        
        file = request.files['video']
        print(f"File received: {file.filename}, size: {len(file.read())} bytes", file=sys.stderr)
        file.seek(0)  # Reset file pointer
        
        if file.filename == '':
            print("ERROR: Empty filename", file=sys.stderr)
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            print(f"ERROR: Invalid file format: {file.filename}", file=sys.stderr)
            return jsonify({'error': 'Invalid file format. Allowed: ' + ', '.join(ALLOWED_EXTENSIONS)}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        print(f"Saving file to: {video_path}", file=sys.stderr)
        file.save(video_path)
        
        # Extract audio from video
        print("Extracting audio from video...", file=sys.stderr)
        audio_path = extract_audio_from_video(video_path)
        
        # Transcribe audio
        print("Transcribing audio...", file=sys.stderr)
        transcript_data = transcribe_audio(audio_path)
        transcript = transcript_data['text']
        duration = transcript_data.get('duration')
        print(f"Transcription complete: {len(transcript)} characters", file=sys.stderr)
        
        # Analyze interview
        print("Analyzing interview...", file=sys.stderr)
        analysis = analyze_interview(transcript)
        print(f"Analysis complete: {len(analysis)} characters", file=sys.stderr)
        
        # Count filler words
        print("Counting filler words...", file=sys.stderr)
        filler_analysis = count_filler_words(transcript, duration)
        print(f"Filler word count: {filler_analysis['total']}", file=sys.stderr)
        
        # Clean up temp files
        try:
            os.remove(video_path)
            if os.path.exists(audio_path):
                os.remove(audio_path)
            print("Temp files cleaned up", file=sys.stderr)
        except:
            pass
        
        print("=== UPLOAD COMPLETE ===", file=sys.stderr)
        return jsonify({
            'success': True,
            'transcript': transcript,
            'analysis': analysis,
            'fillerWords': filler_analysis
        }), 200
    
    except Exception as e:
        print(f"ERROR in upload_video: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        return jsonify({'error': str(e)}), 500

@app.route('/api/analyze-transcript', methods=['POST'])
def analyze_transcript():
    """Analyze just the transcript without video"""
    try:
        data = request.get_json()
        
        if not data or 'transcript' not in data:
            return jsonify({'error': 'No transcript provided'}), 400
        
        transcript = data['transcript']
        
        # Analyze interview
        analysis = analyze_interview(transcript)
        
        # Count filler words
        filler_analysis = count_filler_words(transcript)
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'fillerWords': filler_analysis
        }), 200
    
    except Exception as e:
        print(f"ERROR in analyze_transcript: {str(e)}", file=sys.stderr)
        return jsonify({'error': str(e)}), 500

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File is too large. Maximum size is 500MB.'}), 413

@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        response = jsonify({'status': 'OK'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        return response, 200

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5001)
