
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from utils.gemini_service import GeminiService

class TestClassification(unittest.TestCase):
    def setUp(self):
        # Mock config to avoid API key validation
        with patch('config.Config.validate'):
            self.service = GeminiService()
            # Mock client
            self.service.client = MagicMock()
            self.service.model = "test-model"
            self.service.stub_mode = False

    def test_classify_eye_priority(self):
        # Test that 'eye' is prioritized over 'skin'
        mock_response = MagicMock()
        mock_response.text = "The image shows skin around the eye."
        self.service.client.models.generate_content.return_value = mock_response
        
        # We mock _execute_with_retries to just call the function
        self.service._execute_with_retries = lambda f: f()
        
        result = self.service.classify_image(b"fake_image_bytes")
        self.assertEqual(result, "eye")

    def test_classify_skin(self):
        mock_response = MagicMock()
        mock_response.text = "skin"
        self.service.client.models.generate_content.return_value = mock_response
        self.service._execute_with_retries = lambda f: f()
        
        result = self.service.classify_image(b"fake_image_bytes")
        self.assertEqual(result, "skin")

    def test_classify_other(self):
        mock_response = MagicMock()
        mock_response.text = "other"
        self.service.client.models.generate_content.return_value = mock_response
        self.service._execute_with_retries = lambda f: f()
        
        result = self.service.classify_image(b"fake_image_bytes")
        self.assertEqual(result, "other")

    def test_classify_inference(self):
        # Test inference from keywords
        mock_response = MagicMock()
        mock_response.text = "This is an ocular condition."
        self.service.client.models.generate_content.return_value = mock_response
        self.service._execute_with_retries = lambda f: f()
        
        result = self.service.classify_image(b"fake_image_bytes")
        self.assertEqual(result, "eye")

if __name__ == '__main__':
    unittest.main()
