import unittest
from app import app

class AppRouteTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_homepage_category_cards_open_photo_dialog(self):
        response = self.client.get("/")
        self.assertIn(b'data-animal="Cattle"', response.data)
        self.assertIn(b'data-animal="Buffalo"', response.data)
        self.assertIn(b'class="art-open"', response.data)
        self.assertIn(b'id="photoPlus"', response.data)
        self.assertIn(b"<strong>Add a photo</strong>", response.data)
        self.assertIn(b'id="photoOptions" hidden', response.data)
        self.assertNotIn(b"category-choices", response.data)
        self.assertIn(b"Take Photo", response.data)
        self.assertIn(b"Choose from Gallery", response.data)
        self.assertIn(b"Browse Files", response.data)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)

    def test_all_main_pages_render(self):
        for path in ("/classify", "/about", "/how-it-works", "/dashboard", "/history", "/contact"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

if __name__ == "__main__":
    unittest.main()
