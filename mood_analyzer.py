"""
Mood Analyzer Module
Handles sentiment analysis
Time-series analysis of mood patterns
"""

import re
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from textblob import TextBlob
from config import Config


class MoodAnalyzer:
    """
    Analyzes conversation text for mood indicators and tracks patterns over time.
    Uses sentiment analysis and keyword detection for mood scoring.
    """
    
    def __init__(self):
        self.config = Config()
        
        # Positive and negative word lists for enhanced analysis
        self.positive_words = {
            'happy', 'joy', 'excited', 'grateful', 'hopeful', 'peaceful',
            'calm', 'content', 'loved', 'supported', 'better', 'improving',
            'optimistic', 'energetic', 'motivated', 'proud', 'accomplished'
        }
        
        self.negative_words = {
            'sad', 'depressed', 'anxious', 'worried', 'stressed', 'lonely',
            'hopeless', 'tired', 'exhausted', 'overwhelmed', 'scared', 'angry',
            'frustrated', 'worthless', 'empty', 'numb', 'isolated', 'afraid'
        }
        
        self.intensity_modifiers = {
            'very': 1.5, 'really': 1.5, 'extremely': 2.0, 'so': 1.3,
            'somewhat': 0.7, 'a little': 0.5, 'slightly': 0.5
        }
    
    def analyze_text(self, text: str) -> Dict:
        """
        Analyze text for mood indicators.
        
        Returns:
            Dict with mood_score (1-10), sentiment, and detected emotions
        """
        text_lower = text.lower()
        
        # Check for crisis keywords first
        crisis_detected = self._check_crisis_keywords(text_lower)
        
        # Get base sentiment from TextBlob
        blob = TextBlob(text)
        base_sentiment = blob.sentiment.polarity  # -1 to 1
        
        # Count positive and negative words
        pos_count = sum(1 for word in self.positive_words if word in text_lower)
        neg_count = sum(1 for word in self.negative_words if word in text_lower)
        
        # Calculate word-based adjustment
        word_adjustment = (pos_count - neg_count) * 0.1
        
        # Combine scores
        combined_sentiment = base_sentiment + word_adjustment
        combined_sentiment = max(-1, min(1, combined_sentiment))  # Clamp to [-1, 1]
        
        # Convert to 1-10 scale
        mood_score = self._sentiment_to_mood_score(combined_sentiment)
        
        # If crisis detected, cap the mood score
        if crisis_detected:
            mood_score = min(mood_score, 2)
        
        # Detect specific emotions
        emotions = self._detect_emotions(text_lower)
        
        return {
            'mood_score': mood_score,
            'sentiment': combined_sentiment,
            'emotions': emotions,
            'crisis_detected': crisis_detected,
            'confidence': blob.sentiment.subjectivity
        }
    
    def _sentiment_to_mood_score(self, sentiment: float) -> int:
        """Convert sentiment (-1 to 1) to mood score (1-10)"""
        # Map -1 to 1, 0 to 5.5, 1 to 10
        score = ((sentiment + 1) / 2) * 9 + 1
        return round(score)
    
    def _check_crisis_keywords(self, text: str) -> bool:
        """Check if text contains crisis keywords"""
        for keyword in self.config.CRISIS_KEYWORDS:
            if keyword in text:
                return True
        return False
    
    def _detect_emotions(self, text: str) -> List[str]:
        """Detect specific emotions in text"""
        emotions = []
        
        emotion_keywords = {
            'anxiety': ['anxious', 'worried', 'nervous', 'panic', 'fear'],
            'sadness': ['sad', 'depressed', 'down', 'unhappy', 'miserable'],
            'anger': ['angry', 'frustrated', 'irritated', 'mad', 'furious'],
            'loneliness': ['lonely', 'alone', 'isolated', 'abandoned'],
            'stress': ['stressed', 'overwhelmed', 'pressure', 'burnout'],
            'hope': ['hopeful', 'optimistic', 'better', 'improving'],
            'happiness': ['happy', 'joy', 'excited', 'great', 'wonderful']
        }
        
        for emotion, keywords in emotion_keywords.items():
            if any(kw in text for kw in keywords):
                emotions.append(emotion)
        
        return emotions
    
    def analyze_trend(self, mood_history: List[Dict]) -> Dict:
        """
        Analyze mood trends over time.
        
        Args:
            mood_history: List of dicts with 'timestamp' and 'mood_score'
            
        Returns:
            Dict with trend analysis results
        """
        if len(mood_history) < self.config.MIN_ENTRIES_FOR_ANALYSIS:
            return {
                'trend': 'insufficient_data',
                'message': f'Need at least {self.config.MIN_ENTRIES_FOR_ANALYSIS} entries for analysis',
                'warning': False
            }
        
        # Extract scores
        scores = [entry['mood_score'] for entry in mood_history]
        
        # Calculate statistics
        avg_score = sum(scores) / len(scores)
        recent_avg = sum(scores[-3:]) / min(3, len(scores))
        
        # Detect trend direction
        trend = self._calculate_trend_direction(scores)
        
        # Check for significant drops
        significant_drop = self._detect_significant_drop(scores)
        
        # Determine warning level
        warning = (
            recent_avg < self.config.WARNING_THRESHOLD or
            significant_drop or
            trend == 'declining'
        )
        
        return {
            'trend': trend,
            'average_mood': round(avg_score, 1),
            'recent_average': round(recent_avg, 1),
            'significant_drop': significant_drop,
            'warning': warning,
            'recommendation': self._get_recommendation(trend, recent_avg, warning)
        }
    
    def _calculate_trend_direction(self, scores: List[int]) -> str:
        """Calculate overall trend direction"""
        if len(scores) < 2:
            return 'stable'
        
        # Simple linear regression slope
        n = len(scores)
        x_mean = (n - 1) / 2
        y_mean = sum(scores) / n
        
        numerator = sum((i - x_mean) * (scores[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return 'stable'
        
        slope = numerator / denominator
        
        if slope > 0.3:
            return 'improving'
        elif slope < -0.3:
            return 'declining'
        else:
            return 'stable'
    
    def _detect_significant_drop(self, scores: List[int]) -> bool:
        """Detect if there's been a significant recent drop"""
        if len(scores) < 2:
            return False
        
        # Check last two entries
        drop = scores[-2] - scores[-1]
        return drop >= self.config.SIGNIFICANT_DROP_THRESHOLD
    
    def _get_recommendation(self, trend: str, recent_avg: float, warning: bool) -> str:
        """Generate recommendation based on analysis"""
        if warning and recent_avg < 3:
            return "Your recent mood scores are concerning. Please consider reaching out to a mental health professional. Remember, seeking help is a sign of strength."
        elif warning:
            return "I've noticed some changes in your mood patterns. It might be helpful to talk to someone you trust or consider professional support."
        elif trend == 'improving':
            return "Your mood seems to be improving! Keep up the positive practices that are working for you."
        elif trend == 'declining':
            return "Your mood has been trending downward. Consider what might be contributing to this and whether additional support could help."
        else:
            return "Your mood has been relatively stable. Continue taking care of yourself!"


class CheckInManager:
    """Manages daily check-ins and mood tracking"""
    
    def __init__(self):
        self.questions = [
            "How are you feeling today on a scale of 1-10? (1 being very low, 10 being great)",
            "What's one word that describes your mood right now?",
            "Have you been able to do things that usually make you feel good?",
            "How well did you sleep last night?",
            "Is there anything specific on your mind that you'd like to talk about?"
        ]
        
        self.follow_up_questions = {
            'low_mood': [
                "I hear you. Would you like to tell me more about what's been going on?",
                "That sounds difficult. What do you think is contributing to how you feel?",
                "I'm here to listen. Is there something specific bothering you?"
            ],
            'high_mood': [
                "That's wonderful to hear! What's been going well for you?",
                "Great! What activities have you been enjoying?",
                "I'm glad you're feeling good! What's contributing to your positive mood?"
            ],
            'neutral': [
                "Thanks for sharing. What would make today a good day for you?",
                "Is there anything you'd like to focus on or talk about?",
                "How can I best support you today?"
            ]
        }
    
    def get_check_in_question(self, question_index: int = 0) -> str:
        """Get a check-in question by index"""
        if 0 <= question_index < len(self.questions):
            return self.questions[question_index]
        return self.questions[0]
    
    def get_follow_up(self, mood_score: int) -> str:
        """Get appropriate follow-up based on mood score"""
        import random
        
        if mood_score <= 3:
            return random.choice(self.follow_up_questions['low_mood'])
        elif mood_score >= 7:
            return random.choice(self.follow_up_questions['high_mood'])
        else:
            return random.choice(self.follow_up_questions['neutral'])
