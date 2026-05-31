"""City configuration for the weather pipeline.

To add a new city, append a dict with keys: name, latitude, longitude.
No logic changes required elsewhere.
"""

CITIES = [
    {"name": "Montreal", "latitude": 45.5017, "longitude": -73.5673},
    {"name": "Toronto", "latitude": 43.6510, "longitude": -79.3470},
    {"name": "New York", "latitude": 40.7128, "longitude": -74.0060},
]
