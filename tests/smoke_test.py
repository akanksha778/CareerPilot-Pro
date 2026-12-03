"""Manual smoke test: run from project root after installing requirements."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from fastapi.testclient import TestClient
from main import app


def run():
    client = TestClient(app)
    assert client.get('/api/health').status_code == 200
    assert client.get('/', follow_redirects=False).status_code == 303
    email = 'smoke.student@example.test'
    response = client.post('/api/auth/signup', json={'name': 'Smoke Student', 'email': email, 'password': 'DemoPassword123'})
    assert response.status_code in (200, 409), response.text
    assert client.get('/api/profile').status_code == 200
    profile = client.get('/api/profile').json()
    profile.update({'target_role': 'Data Analyst', 'skills': ['python', 'sql', 'excel']})
    assert client.put('/api/profile', json=profile).status_code == 200
    assert client.get('/api/recommendations').status_code == 200
    roadmap = client.get('/api/roadmap')
    assert roadmap.status_code == 200 and len(roadmap.json().get('weeks', [])) == 4
    assert client.get('/api/questions?limit=10').json()['total'] > 0
    assert client.get('/api/progress').status_code == 200
    client.post('/api/auth/logout')
    assert client.get('/api/profile').status_code == 401
    print('CareerPilot smoke test passed.')

if __name__ == '__main__':
    run()
