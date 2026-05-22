import os
import json

# Use in-memory SQLite for tests
os.environ['DATABASE_URI'] = 'sqlite:///:memory:'

from app import app


def test_health_endpoint():
    client = app.test_client()
    res = client.get('/api/health')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'healthy'


def test_start_conversation():
    client = app.test_client()
    payload = {'user_id': 'test-user-123'}
    res = client.post('/api/start', json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert 'session_id' in data
    assert data['user_id'] == 'test-user-123'
    assert 'greeting' in data
