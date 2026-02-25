# Create a USGSClient class that fetches earthquake data from USGS API
# 
# Requirements:
# 1. Import: requests, json, logging, datetime, timedelta from datetime, List and Dict from typing
# 2. Import get_config from odie.config
# 3. Create logger: logger = logging.getLogger(__name__)
#
# 4. Class USGSClient:
#    - __init__(self): 
#      - Load config using get_config()
#      - Set self.base_url from config['api']['usgs']['base_url']
#      - Set self.timeout from config['api']['usgs']['timeout']
#      - Log initialization
#
#    - fetch_earthquakes(self, days: int = 7, min_magnitude: float = 0.0) -> List[Dict]:
#      - Calculate time range: end_time = utcnow(), start_time = utcnow() - timedelta(days)
#      - Format as ISO strings: YYYY-MM-DDTHH:MM:SS
#      - Build params dict: format=geojson, starttime, endtime, minmagnitude
#      - Make GET request to self.base_url with params and timeout
#      - Handle requests.RequestException, log errors, return empty list on failure
#      - Parse JSON response, get 'features' array
#      - For each feature, call self._normalize_event(feature)
#      - Return list of normalized events
#      - Log: number fetched, number normalized
#
#    - _normalize_event(self, feature: dict) -> dict:
#      - Extract properties and geometry from feature
#      - Get coordinates = geometry['coordinates']
#      - Get magnitude = properties.get('mag')
#      - Calculate severity:
#        - if magnitude >= 6.0: severity = "high"
#        - elif magnitude >= 4.0: severity = "medium"  
#        - else: severity = "low"
#        - if magnitude is None: severity = None
#      - Convert timestamp: properties['time'] is in milliseconds, convert to datetime, format as ISO8601 with Z
#      - Return dict with:
#        - id: feature['id']
#        - source: "USGS"
#        - event_type: "earthquake"
#        - magnitude: magnitude
#        - latitude: coordinates[1]
#        - longitude: coordinates[0]
#        - depth: coordinates[2] if exists else None
#        - timestamp: ISO8601 string with Z
#        - severity: severity
#        - raw_json: json.dumps(feature)
#
# 5. Add test code at bottom:
#    if __name__ == "__main__":
#        from odie.utils.logger import get_logger
#        logger = get_logger(__name__)
#        client = USGSClient()
#        events = client.fetch_earthquakes(days=1, min_magnitude=4.0)
#        print(f"\n{'='*60}")
#        print(f"FETCHED {len(events)} EARTHQUAKES")
#        print(f"{'='*60}\n")
#        if events:
#            for i, event in enumerate(events[:3], 1):
#                print(f"Event {i}:")
#                print(f"  ID: {event['id']}")
#                print(f"  Magnitude: {event['magnitude']}")
#                print(f"  Location: ({event['latitude']}, {event['longitude']})")
#                print(f"  Time: {event['timestamp']}")
#                print(f"  Severity: {event['severity']}")
#                print()
#        else:
#            print("No events fetched. Check logs for errors.")
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List

import requests

from odie.config import get_config

logger = logging.getLogger(__name__)


class USGSClient:
    """Client for fetching earthquake data from the USGS API."""

    def __init__(self) -> None:
        config = get_config()
        self.base_url = config["api"]["usgs"]["base_url"]
        self.timeout = config["api"]["usgs"]["timeout"]
        logger.info("USGSClient initialized")

    def fetch_earthquakes(self, days: int = 7, min_magnitude: float = 0.0) -> List[Dict]:
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)

        start_str = start_time.strftime("%Y-%m-%dT%H:%M:%S")
        end_str = end_time.strftime("%Y-%m-%dT%H:%M:%S")

        params = {
            "format": "geojson",
            "starttime": start_str,
            "endtime": end_str,
            "minmagnitude": min_magnitude,
        }

        try:
            response = requests.get(self.base_url, params=params, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.error(f"USGS request failed: {exc}")
            return []

        data = response.json()
        features = data.get("features", [])
        logger.info(f"USGS fetched {len(features)} events")

        normalized: List[Dict] = []
        for feature in features:
            normalized.append(self._normalize_event(feature))

        logger.info(f"USGS normalized {len(normalized)} events")
        return normalized

    def _normalize_event(self, feature: dict) -> dict:
        properties = feature.get("properties", {})
        geometry = feature.get("geometry", {})
        coordinates = geometry.get("coordinates", [None, None, None])

        magnitude = properties.get("mag")
        if magnitude is None:
            severity = None
        elif magnitude >= 6.0:
            severity = "high"
        elif magnitude >= 4.0:
            severity = "medium"
        else:
            severity = "low"

        timestamp_ms = properties.get("time")
        timestamp = None
        if timestamp_ms is not None:
            dt = datetime.utcfromtimestamp(timestamp_ms / 1000.0)
            timestamp = dt.strftime("%Y-%m-%dT%H:%M:%SZ")

        return {
            "id": feature.get("id"),
            "source": "USGS",
            "event_type": "earthquake",
            "magnitude": magnitude,
            "latitude": coordinates[1],
            "longitude": coordinates[0],
            "depth": coordinates[2] if len(coordinates) > 2 else None,
            "timestamp": timestamp,
            "severity": severity,
            "raw_json": json.dumps(feature),
        }


if __name__ == "__main__":
    from odie.utils.logger import get_logger

    logger = get_logger(__name__)
    client = USGSClient()
    events = client.fetch_earthquakes(days=1, min_magnitude=4.0)
    print(f"\n{'='*60}")
    print(f"FETCHED {len(events)} EARTHQUAKES")
    print(f"{'='*60}\n")
    if events:
        for i, event in enumerate(events[:3], 1):
            print(f"Event {i}:")
            print(f"  ID: {event['id']}")
            print(f"  Magnitude: {event['magnitude']}")
            print(f"  Location: ({event['latitude']}, {event['longitude']})")
            print(f"  Time: {event['timestamp']}")
            print(f"  Severity: {event['severity']}")
            print()
    else:
        print("No events fetched. Check logs for errors.")