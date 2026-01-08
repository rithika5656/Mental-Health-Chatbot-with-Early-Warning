"""
Database Models and Manager
Handles data storage with privacy-first approach
"""

import uuid
import hashlib
from datetime import datetime
from typing import Optional, List, Dict
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import Config

Base = declarative_base()


class AnonymousUser(Base):
    """
    User model with anonymized identification.
    No personally identifiable information is stored.
    """
    __tablename__ = 'anonymous_users'
    
    id = Column(String(64), primary_key=True)  # Hashed anonymous ID
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    consent_given = Column(Boolean, default=False)
    data_retention_days = Column(Integer, default=30)


class MoodEntry(Base):
    """
    Mood tracking entries.
    Stores mood scores without identifying information.
    """
    __tablename__ = 'mood_entries'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(64), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    mood_score = Column(Integer, nullable=False)  # 1-10 scale
    sentiment_score = Column(Float)  # -1 to 1
    detected_emotions = Column(Text)  # JSON string of emotions
    crisis_flag = Column(Boolean, default=False)
    
    
class ConversationLog(Base):
    """
    Anonymized conversation logs for pattern analysis.
    Messages are not stored verbatim - only metadata and analysis results.
    """
    __tablename__ = 'conversation_logs'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(64), nullable=False)
    session_id = Column(String(36), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    message_type = Column(String(20))  # 'user' or 'bot'
    mood_score = Column(Integer)
    emotions_detected = Column(Text)  # JSON string
    word_count = Column(Integer)  # Only count, not content
    

class DatabaseManager:
    """
    Manages database operations with privacy-first approach.
    All data is anonymized and users can request deletion.
    """
    
    def __init__(self, database_uri: str = None):
        self.config = Config()
        self.database_uri = database_uri or self.config.DATABASE_URI
        self.engine = create_engine(self.database_uri)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
    
    @staticmethod
    def generate_anonymous_id(identifier: str) -> str:
        """
        Generate anonymous user ID from any identifier.
        Uses SHA-256 hashing for anonymization.
        """
        salt = "mental_health_chatbot_2024"
        salted = f"{salt}:{identifier}"
        return hashlib.sha256(salted.encode()).hexdigest()
    
    def create_user(self, identifier: str, consent: bool = False) -> AnonymousUser:
        """Create a new anonymous user"""
        anonymous_id = self.generate_anonymous_id(identifier)
        
        existing = self.session.query(AnonymousUser).filter_by(id=anonymous_id).first()
        if existing:
            existing.last_active = datetime.utcnow()
            self.session.commit()
            return existing
        
        user = AnonymousUser(
            id=anonymous_id,
            consent_given=consent
        )
        self.session.add(user)
        self.session.commit()
        return user
    
    def update_consent(self, user_id: str, consent: bool) -> bool:
        """Update user's consent status"""
        user = self.session.query(AnonymousUser).filter_by(id=user_id).first()
        if user:
            user.consent_given = consent
            self.session.commit()
            return True
        return False
    
    def add_mood_entry(self, user_id: str, mood_score: int, 
                       sentiment_score: float = None, 
                       emotions: List[str] = None,
                       crisis_flag: bool = False) -> MoodEntry:
        """Add a mood tracking entry"""
        import json
        
        entry = MoodEntry(
            user_id=user_id,
            mood_score=mood_score,
            sentiment_score=sentiment_score,
            detected_emotions=json.dumps(emotions) if emotions else None,
            crisis_flag=crisis_flag
        )
        self.session.add(entry)
        self.session.commit()
        return entry
    
    def get_mood_history(self, user_id: str, days: int = 30) -> List[Dict]:
        """Get user's mood history for the specified number of days"""
        from datetime import timedelta
        
        cutoff = datetime.utcnow() - timedelta(days=days)
        entries = self.session.query(MoodEntry).filter(
            MoodEntry.user_id == user_id,
            MoodEntry.timestamp >= cutoff
        ).order_by(MoodEntry.timestamp).all()
        
        return [
            {
                'timestamp': entry.timestamp.isoformat(),
                'mood_score': entry.mood_score,
                'sentiment_score': entry.sentiment_score,
                'crisis_flag': entry.crisis_flag
            }
            for entry in entries
        ]
    
    def log_conversation(self, user_id: str, session_id: str,
                         message_type: str, mood_score: int = None,
                         emotions: List[str] = None, word_count: int = 0) -> ConversationLog:
        """Log conversation metadata (not content) for analysis"""
        import json
        
        log = ConversationLog(
            user_id=user_id,
            session_id=session_id,
            message_type=message_type,
            mood_score=mood_score,
            emotions_detected=json.dumps(emotions) if emotions else None,
            word_count=word_count
        )
        self.session.add(log)
        self.session.commit()
        return log
    
    def delete_user_data(self, user_id: str) -> bool:
        """
        Delete all data associated with a user.
        This is a user's right under privacy regulations.
        """
        try:
            # Delete mood entries
            self.session.query(MoodEntry).filter_by(user_id=user_id).delete()
            
            # Delete conversation logs
            self.session.query(ConversationLog).filter_by(user_id=user_id).delete()
            
            # Delete user record
            self.session.query(AnonymousUser).filter_by(id=user_id).delete()
            
            self.session.commit()
            return True
        except Exception as e:
            self.session.rollback()
            print(f"Error deleting user data: {e}")
            return False
    
    def get_user_statistics(self, user_id: str) -> Dict:
        """Get aggregated statistics for a user (no raw data)"""
        entries = self.session.query(MoodEntry).filter_by(user_id=user_id).all()
        
        if not entries:
            return {'message': 'No data available'}
        
        scores = [e.mood_score for e in entries]
        
        return {
            'total_entries': len(entries),
            'average_mood': round(sum(scores) / len(scores), 2),
            'highest_mood': max(scores),
            'lowest_mood': min(scores),
            'crisis_events': sum(1 for e in entries if e.crisis_flag),
            'first_entry': min(e.timestamp for e in entries).isoformat(),
            'last_entry': max(e.timestamp for e in entries).isoformat()
        }
    
    def close(self):
        """Close database session"""
        self.session.close()
