"""
Mental Health Chatbot with Early Warning
Flask Application Entry Point
"""

import uuid
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from chatbot import ChatbotEngine, ConversationManager
from mood_analyzer import MoodAnalyzer
from database import DatabaseManager
from config import Config
from logger import setup_logging
import logging

app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY
CORS(app)

# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize components
chatbot = ChatbotEngine()
mood_analyzer = MoodAnalyzer()

# Store conversation managers (in production, use Redis or similar)
conversation_managers = {}


def get_conversation_manager(user_id: str) -> ConversationManager:
    """Get or create conversation manager for user"""
    if user_id not in conversation_managers:
        conversation_managers[user_id] = ConversationManager(user_id)
    return conversation_managers[user_id]


@app.before_request
def log_request_info():
    logger.info(f"Incoming request: {request.method} {request.path} from {request.remote_addr}")


@app.after_request
def log_response_info(response):
    logger.info(f"Response: {request.method} {request.path} -> {response.status}")
    return response


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    logger.exception('Unhandled exception')
    return jsonify({'error': 'Internal server error'}), 500


@app.route('/')
def home():
    """Serve the main chat interface"""
    return render_template('index.html')


@app.route('/api/start', methods=['POST'])
def start_conversation():
    """Start a new conversation session"""
    # Generate anonymous session ID
    session_id = str(uuid.uuid4())
    user_id = request.json.get('user_id', str(uuid.uuid4()))
    
    # Initialize database manager and create user
    db = DatabaseManager()
    db.create_user(user_id, consent=True)
    db.close()
    
    # Get conversation manager
    conv_manager = get_conversation_manager(user_id)
    
    # Get greeting
    greeting = chatbot.get_greeting()
    disclaimer = chatbot.get_disclaimer()
    
    conv_manager.add_message('bot', greeting)
    
    return jsonify({
        'session_id': session_id,
        'user_id': user_id,
        'greeting': greeting,
        'disclaimer': disclaimer,
        'message': 'Conversation started successfully'
    })


@app.route('/api/chat', methods=['POST'])
def chat():
    """Process chat message and return response"""
    data = request.json
    user_message = data.get('message', '')
    user_id = data.get('user_id')
    session_id = data.get('session_id')
    
    if not user_message:
        return jsonify({'error': 'No message provided'}), 400
    
    if not user_id:
        return jsonify({'error': 'No user ID provided'}), 400
    
    # Get conversation manager
    conv_manager = get_conversation_manager(user_id)
    
    # Process message through chatbot
    result = chatbot.process_message(
        user_message,
        conv_manager.get_recent_history()
    )
    
    # Store mood entry in database
    db = DatabaseManager()
    mood_analysis = result['mood_analysis']
    db.add_mood_entry(
        user_id=user_id,
        mood_score=mood_analysis['mood_score'],
        sentiment_score=mood_analysis['sentiment'],
        emotions=mood_analysis['emotions'],
        crisis_flag=mood_analysis.get('crisis_detected', False)
    )
    
    # Log conversation (metadata only)
    db.log_conversation(
        user_id=user_id,
        session_id=session_id,
        message_type='user',
        mood_score=mood_analysis['mood_score'],
        emotions=mood_analysis['emotions'],
        word_count=len(user_message.split())
    )
    db.close()
    
    # Add to conversation history
    conv_manager.add_message('user', user_message, mood_analysis['mood_score'])
    conv_manager.add_message('bot', result['response'])
    
    return jsonify({
        'response': result['response'],
        'mood_score': mood_analysis['mood_score'],
        'emotions': mood_analysis['emotions'],
        'crisis_alert': result.get('crisis_alert', False),
        'suggested_resources': result.get('suggested_resources', False)
    })


@app.route('/api/check-in', methods=['POST'])
def mood_check_in():
    """Handle mood check-in"""
    data = request.json
    mood_score = data.get('mood_score')
    user_id = data.get('user_id')
    
    if not mood_score or not user_id:
        return jsonify({'error': 'Missing mood_score or user_id'}), 400
    
    try:
        mood_score = int(mood_score)
        if not 1 <= mood_score <= 10:
            raise ValueError()
    except ValueError:
        return jsonify({'error': 'Mood score must be between 1 and 10'}), 400
    
    # Store in database
    db = DatabaseManager()
    db.add_mood_entry(user_id=user_id, mood_score=mood_score)
    db.close()
    
    # Get response
    response = chatbot.get_mood_check_in_response(mood_score)
    
    return jsonify({
        'response': response,
        'mood_score': mood_score
    })


@app.route('/api/mood-history', methods=['GET'])
def get_mood_history():
    """Get user's mood history and analysis"""
    user_id = request.args.get('user_id')
    days = request.args.get('days', 30, type=int)
    
    if not user_id:
        return jsonify({'error': 'No user ID provided'}), 400
    
    db = DatabaseManager()
    history = db.get_mood_history(user_id, days)
    
    # Analyze trends
    trend_analysis = mood_analyzer.analyze_trend(history)
    
    # Get statistics
    stats = db.get_user_statistics(user_id)
    db.close()
    
    return jsonify({
        'history': history,
        'analysis': trend_analysis,
        'statistics': stats
    })


@app.route('/api/crisis-resources', methods=['GET'])
def get_crisis_resources():
    """Get crisis resources"""
    return jsonify({
        'resources': Config.CRISIS_RESOURCES,
        'message': 'If you are in crisis, please reach out to one of these resources immediately.'
    })


@app.route('/api/delete-data', methods=['DELETE'])
def delete_user_data():
    """Delete all user data (privacy right)"""
    user_id = request.json.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'No user ID provided'}), 400
    
    db = DatabaseManager()
    success = db.delete_user_data(user_id)
    db.close()
    
    if success:
        # Clear conversation manager
        if user_id in conversation_managers:
            del conversation_managers[user_id]
        
        return jsonify({'message': 'All your data has been deleted successfully'})
    else:
        return jsonify({'error': 'Failed to delete data'}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'Mental Health Chatbot'})


if __name__ == '__main__':
    print("🧠💚 Mental Health Chatbot with Early Warning")
    print("=" * 50)
    print("⚠️  DISCLAIMER: This is NOT a diagnostic tool.")
    print("    Always consult mental health professionals.")
    print("=" * 50)
    print("\nStarting server...")
    app.run(debug=Config.DEBUG, port=5000)
