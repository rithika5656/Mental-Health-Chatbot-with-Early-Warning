"""
Configuration settings for Mental Health Chatbot
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application configuration"""
    
    # App Settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # Database
    DATABASE_URI = os.getenv('DATABASE_URI', 'sqlite:///mental_health_chatbot.db')
    
    # Model Settings
    MODEL_NAME = os.getenv('MODEL_NAME', 'microsoft/DialoGPT-medium')
    MAX_RESPONSE_LENGTH = 150
    
    # Mood Analysis Settings
    MOOD_SCALE_MIN = 1
    MOOD_SCALE_MAX = 10
    WARNING_THRESHOLD = 3  # Mood score below this triggers warning
    SIGNIFICANT_DROP_THRESHOLD = 2  # Drop of this much triggers alert
    
    # Check-in Settings
    CHECK_IN_INTERVAL_HOURS = 24
    MIN_ENTRIES_FOR_ANALYSIS = 3
    
    # Crisis Keywords (triggers immediate resources)
    CRISIS_KEYWORDS = [
        'suicide', 'kill myself', 'end it all', 'want to die',
        'self harm', 'hurt myself', 'no reason to live',
        'better off dead', 'can\'t go on'
    ]
    
    # Crisis Resources
    CRISIS_RESOURCES = {
        'US': {
            'hotline': '988 (Suicide & Crisis Lifeline)',
            'text': 'Text HOME to 741741',
            'website': 'https://988lifeline.org/'
        },
        'UK': {
            'hotline': '116 123 (Samaritans)',
            'text': 'Text SHOUT to 85258',
            'website': 'https://www.samaritans.org/'
        },
        'International': {
            'website': 'https://www.iasp.info/resources/Crisis_Centres/'
        }
    }
