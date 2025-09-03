#!/usr/bin/env python3
# Quick test to verify the route works

import sys
sys.path.append('.')
from app import app

# Test the route directly
with app.test_client() as client:
    print("Testing /api/daily-messages route...")
    response = client.get('/api/daily-messages?date=2025-09-03&format=json&limit=10')
    
    print(f"Status Code: {response.status_code}")
    print(f"Content Type: {response.content_type}")
    
    if response.status_code == 200:
        print("✅ Route works!")
        data = response.get_json()
        print(f"Response keys: {list(data.keys()) if data else 'No JSON data'}")
    else:
        print("❌ Route failed")
        print(f"Response: {response.data.decode()[:200]}...")