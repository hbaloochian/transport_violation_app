import unittest
from app.services.api_client import ApiClient, ApiError

class ApiValidationTests(unittest.TestCase):
    def test_rejects_http(self):
        with self.assertRaises(ApiError):
            ApiClient.validate_url('http://example.com')
    def test_accepts_https(self):
        ApiClient.validate_url('https://example.com/api')

if __name__ == '__main__':
    unittest.main()
