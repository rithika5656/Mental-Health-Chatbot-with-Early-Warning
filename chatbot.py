"""
Chatbot Engine Module
Handles conversation flow and response generation
"""

import random
from typing import Dict, List, Optional, Tuple
from mood_analyzer import MoodAnalyzer, CheckInManager
from config import Config


class ChatbotEngine:
    """
    Main chatbot engine that handles conversation flow,
    integrates mood analysis, and generates appropriate responses.
    """
    
    def __init__(self):
        self.config = Config()
        self.mood_analyzer = MoodAnalyzer()
        self.check_in_manager = CheckInManager()
        
        # Conversation states
        self.STATE_GREETING = 'greeting'
        self.STATE_CHECK_IN = 'check_in'
        self.STATE_CONVERSATION = 'conversation'
        self.STATE_CRISIS = 'crisis'
        
        # Response templates
        self.greetings = [
            "Hello! I'm here to chat and support your mental wellness. How are you feeling today?",
            "Hi there! Welcome back. I'm ready to listen. How's your day going?",
            "Hey! It's good to see you. Would you like to do a quick check-in or just chat?",
        ]
        
        self.empathetic_responses = {
            'sadness': [
                "I hear that you're feeling sad. It's okay to feel this way. Would you like to tell me more?",
                "Sadness can be really heavy to carry. I'm here to listen without judgment.",
                "Thank you for sharing that with me. What do you think might help you feel a bit better?"
            ],
            'anxiety': [
                "Anxiety can feel overwhelming. Let's take a moment - you're safe here.",
                "I understand anxiety can be difficult. Would you like to try a quick breathing exercise?",
                "It's brave of you to talk about your anxiety. What's been triggering these feelings?"
            ],
            'loneliness': [
                "Feeling lonely is really hard. I want you to know that reaching out was a good step.",
                "Loneliness can be painful. You're not alone right now - I'm here with you.",
                "Connection is so important. Have you been able to talk to anyone else lately?"
            ],
            'stress': [
                "It sounds like you're under a lot of pressure. That's exhausting.",
                "Stress can really take a toll. What's been demanding the most from you lately?",
                "Let's talk about what's stressing you. Sometimes sharing the load helps."
            ],
            'anger': [
                "It's okay to feel angry. Would you like to talk about what's frustrating you?",
                "Anger often signals that something important to us isn't being met. What's going on?",
                "I can hear that you're frustrated. Let's explore what's behind these feelings."
            ],
            'hope': [
                "It's wonderful to hear some hope in your words! What's giving you that feeling?",
                "Hope is powerful. Hold onto that feeling.",
                "That's great to hear! What positive changes have you noticed?"
            ],
            'happiness': [
                "That's wonderful! I'm so glad you're feeling good!",
                "Your positive energy is great! What's been making you happy?",
                "It's lovely to hear you're doing well! Keep nurturing those good feelings."
            ]
        }
        
        self.supportive_statements = [
            "Thank you for sharing that with me.",
            "I appreciate you opening up.",
            "Your feelings are valid.",
            "It takes courage to talk about these things.",
            "I'm here for you.",
            "You're not alone in this.",
        ]
        
        self.coping_suggestions = [
            "Have you tried taking a few deep breaths? It can help calm the nervous system.",
            "Sometimes a short walk can help shift our perspective.",
            "Writing down your thoughts might help process what you're feeling.",
            "Reaching out to a friend or family member could provide some support.",
            "Is there a small act of self-care you could do for yourself today?",
            "Remember that it's okay to take things one moment at a time."
        ]
    
    def get_greeting(self) -> str:
        """Return a random greeting message"""
        return random.choice(self.greetings)
    
    def process_message(self, message: str, conversation_history: List[Dict] = None) -> Dict:
        """
        Process user message and generate appropriate response.
        
        Args:
            message: User's input message
            conversation_history: Previous messages in conversation
            
        Returns:
            Dict with response, mood_analysis, and any warnings
        """
        # Analyze mood from message
        mood_analysis = self.mood_analyzer.analyze_text(message)
        
        # Check for crisis
        if mood_analysis['crisis_detected']:
            return self._handle_crisis_response(mood_analysis)
        
        # Generate response based on detected emotions
        response = self._generate_response(message, mood_analysis)
        
        return {
            'response': response,
            'mood_analysis': mood_analysis,
            'requires_follow_up': mood_analysis['mood_score'] <= 4,
            'suggested_resources': mood_analysis['mood_score'] <= 3
        }
    
    def _handle_crisis_response(self, mood_analysis: Dict) -> Dict:
        """Generate crisis response with resources"""
        crisis_response = """I'm concerned about what you've shared. Your safety matters, and I want you to know that help is available.

🆘 **If you're in crisis, please reach out:**

**US:**
- Call or text 988 (Suicide & Crisis Lifeline)
- Text HOME to 741741 (Crisis Text Line)

**UK:**
- Call 116 123 (Samaritans)
- Text SHOUT to 85258

**International:**
- Visit https://www.iasp.info/resources/Crisis_Centres/

You don't have to face this alone. A trained counselor can help right now.

Would you like to continue talking with me while you consider reaching out to one of these resources?"""
        
        return {
            'response': crisis_response,
            'mood_analysis': mood_analysis,
            'crisis_alert': True,
            'requires_follow_up': True,
            'suggested_resources': True
        }
    
    def _generate_response(self, message: str, mood_analysis: Dict) -> str:
        """Generate appropriate response based on mood analysis"""
        response_parts = []
        
        # Add supportive statement
        response_parts.append(random.choice(self.supportive_statements))
        
        # Add emotion-specific response if emotions detected
        if mood_analysis['emotions']:
            primary_emotion = mood_analysis['emotions'][0]
            if primary_emotion in self.empathetic_responses:
                response_parts.append(random.choice(self.empathetic_responses[primary_emotion]))
        
        # Add coping suggestion for low mood
        if mood_analysis['mood_score'] <= 4:
            response_parts.append(random.choice(self.coping_suggestions))
        
        # Add professional referral reminder for very low mood
        if mood_analysis['mood_score'] <= 3:
            response_parts.append(
                "\n\n💚 Remember, while I'm here to support you, speaking with a mental health "
                "professional can provide more comprehensive help. Would you like information about "
                "finding support?"
            )
        
        return " ".join(response_parts)
    
    def get_mood_check_in_response(self, mood_score: int) -> str:
        """Generate response to mood check-in score"""
        follow_up = self.check_in_manager.get_follow_up(mood_score)
        
        if mood_score <= 3:
            prefix = "Thank you for being honest with me. "
        elif mood_score <= 6:
            prefix = "Thanks for sharing. "
        else:
            prefix = "That's great to hear! "
        
        return prefix + follow_up
    
    def get_disclaimer(self) -> str:
        """Return important disclaimer about the chatbot"""
        return """⚠️ **Important Disclaimer**

I'm an AI chatbot designed to provide emotional support and help track your mood patterns. 
However, I am **NOT** a replacement for professional mental health care.

- I cannot diagnose mental health conditions
- I cannot provide medical advice
- I cannot handle emergencies

If you're experiencing a mental health crisis, please contact:
- Emergency services (911 in US)
- National Suicide Prevention Lifeline: 988
- Crisis Text Line: Text HOME to 741741

For ongoing mental health support, please consult with a licensed mental health professional.

💚 Your wellbeing matters. Professional help is always a sign of strength, not weakness."""


class ConversationManager:
    """Manages conversation state and history"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.history: List[Dict] = []
        self.current_state = 'greeting'
        self.check_in_progress = False
        self.check_in_step = 0
    
    def add_message(self, role: str, content: str, mood_score: int = None):
        """Add message to conversation history"""
        from datetime import datetime
        
        self.history.append({
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat(),
            'mood_score': mood_score
        })
    
    def get_recent_history(self, n: int = 10) -> List[Dict]:
        """Get last n messages from history"""
        return self.history[-n:] if len(self.history) >= n else self.history
    
    def get_mood_history(self) -> List[Dict]:
        """Extract mood scores from history"""
        return [
            {'timestamp': msg['timestamp'], 'mood_score': msg['mood_score']}
            for msg in self.history
            if msg.get('mood_score') is not None
        ]
