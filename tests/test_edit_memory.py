"""Tests for TAREA D2: fix edit button that deletes data."""
import sys
import os
import unittest
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi.testclient import TestClient
from server import app


class TestEditMemory(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_edit_fact_with_same_value_preserves_data(self):
        """Editing a fact and saving with the same value must NOT empty it."""
        # First, add a fact
        resp = self.client.post("/api/facts", json={"key": "test_key", "value": "test_value"})
        self.assertEqual(resp.status_code, 200)
        
        # Get the facts to find the index
        resp = self.client.get("/api/memory")
        data = resp.json()
        facts = data.get("facts", [])
        test_idx = None
        for i, f in enumerate(facts):
            if f.get("key") == "test_key":
                test_idx = i
                break
        
        self.assertIsNotNone(test_idx, "Test fact should exist")
        
        # Edit with same value
        resp = self.client.put(f"/api/memory/fact/{test_idx}", json={"category": "fact", "index": test_idx, "field": "value", "value": "test_value"})
        self.assertEqual(resp.status_code, 200)
        
        # Verify data is preserved
        resp = self.client.get("/api/memory")
        data = resp.json()
        facts = data.get("facts", [])
        self.assertEqual(facts[test_idx]["value"], "test_value")

    def test_edit_empty_value_rejected(self):
        """Editing with empty value must be rejected with 400."""
        # First, add a fact
        resp = self.client.post("/api/facts", json={"key": "test_key2", "value": "test_value2"})
        self.assertEqual(resp.status_code, 200)
        
        # Get the facts to find the index
        resp = self.client.get("/api/memory")
        data = resp.json()
        facts = data.get("facts", [])
        test_idx = None
        for i, f in enumerate(facts):
            if f.get("key") == "test_key2":
                test_idx = i
                break
        
        self.assertIsNotNone(test_idx, "Test fact should exist")
        
        # Edit with empty value - must be rejected
        resp = self.client.put(f"/api/memory/fact/{test_idx}", json={"category": "fact", "index": test_idx, "field": "value", "value": ""})
        self.assertEqual(resp.status_code, 400, "Empty value must be rejected")


if __name__ == '__main__':
    unittest.main()
