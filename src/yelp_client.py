import os
import requests
from dotenv import load_dotenv

load_dotenv()

YELP_API_BASE = "https://api.yelp.com/v3"


class YelpClient:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("YELP_API_KEY")
        if not self.api_key:
            raise ValueError("YELP_API_KEY is required")
        self.headers = {"Authorization": f"Bearer {self.api_key}"}

    def search_businesses(
        self,
        location: str,
        category: str,
        radius: int = 5000,
        limit: int = 50,
        offset: int = 0,
    ) -> list:
        """Search for businesses by location and category."""
        url = f"{YELP_API_BASE}/businesses/search"
        params = {
            "location": location,
            "categories": category,
            "radius": radius,
            "limit": limit,
            "offset": offset,
        }

        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("businesses", [])

    def search_all_businesses(
        self,
        location: str,
        category: str,
        radius: int = 5000,
        max_results: int = 300,
    ) -> list:
        """Search with pagination, up to max_results."""
        all_businesses = []
        offset = 0
        limit = 50  # Yelp max per request

        while len(all_businesses) < max_results:
            results = self.search_businesses(
                location=location,
                category=category,
                radius=radius,
                limit=limit,
                offset=offset,
            )

            if not results:
                break

            all_businesses.extend(results)
            offset += limit

            # Yelp caps at 1000 results
            if offset >= 1000:
                break

        return all_businesses[:max_results]

    def get_business_details(self, business_id: str) -> dict:
        """Get detailed information for a specific business."""
        url = f"{YELP_API_BASE}/businesses/{business_id}"

        response = requests.get(url, headers=self.headers)
        response.raise_for_status()

        return response.json()

    def get_business_reviews(self, business_id: str, limit: int = 3) -> list:
        """Get reviews for a business (max 3 on free tier)."""
        url = f"{YELP_API_BASE}/businesses/{business_id}/reviews"
        params = {"limit": limit}

        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("reviews", [])
