"""
Hospital Finder Module
Handles hospital search, filtering, and map visualization
"""

import json
import math
from pathlib import Path
import folium
from folium import plugins
from config import Config

class HospitalFinder:
    """Class for finding and displaying nearby hospitals"""
    
    def __init__(self):
        """Initialize hospital finder with database"""
        self.hospitals = self._load_hospitals()
    
    def _load_hospitals(self) -> list:
        """Load hospital data from JSON file"""
        try:
            data_path = Path(__file__).parent.parent / "data" / "hospitals.json"
            with open(data_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading hospitals: {e}")
            return []
    
    @staticmethod
    def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two coordinates using Haversine formula
        
        Args:
            lat1, lon1: First coordinate
            lat2, lon2: Second coordinate
            
        Returns:
            float: Distance in kilometers
        """
        R = 6371  # Earth's radius in kilometers
        
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        
        a = (math.sin(dlat / 2) ** 2 + 
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * 
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    def find_nearby_hospitals(
        self, 
        latitude: float = None, 
        longitude: float = None, 
        max_distance: float = 20.0,
        specialty_keywords: list = None
    ) -> list:
        """
        Find nearby hospitals based on location and optionally filter by specialty
        
        Args:
            latitude: User's latitude (defaults to Config default)
            longitude: User's longitude (defaults to Config default)
            max_distance: Maximum distance in km
            specialty_keywords: List of specialty keywords to filter by
            
        Returns:
            list: Sorted list of nearby hospitals with distance
        """
        if latitude is None:
            latitude = Config.DEFAULT_LATITUDE
        if longitude is None:
            longitude = Config.DEFAULT_LONGITUDE
        
        nearby = []
        
        for hospital in self.hospitals:
            # Calculate distance
            distance = self.calculate_distance(
                latitude, longitude,
                hospital['latitude'], hospital['longitude']
            )
            
            if distance <= max_distance:
                hospital_data = hospital.copy()
                hospital_data['distance_km'] = round(distance, 2)
                
                # Filter by specialty if keywords provided
                if specialty_keywords:
                    specialty_lower = hospital['specialty'].lower()
                    if any(keyword.lower() in specialty_lower for keyword in specialty_keywords):
                        hospital_data['relevance'] = 'high'
                        nearby.append(hospital_data)
                    else:
                        hospital_data['relevance'] = 'general'
                        nearby.append(hospital_data)
                else:
                    hospital_data['relevance'] = 'general'
                    nearby.append(hospital_data)
        
        # Sort by relevance (high first) then by distance
        nearby.sort(key=lambda x: (x['relevance'] != 'high', x['distance_km']))
        
        return nearby
    
    def create_hospital_map(
        self, 
        hospitals: list, 
        center_lat: float = None, 
        center_lon: float = None
    ) -> folium.Map:
        """
        Create an interactive Folium map with hospital markers
        
        Args:
            hospitals: List of hospital dictionaries
            center_lat: Center latitude for the map
            center_lon: Center longitude for the map
            
        Returns:
            folium.Map: Interactive map object
        """
        if center_lat is None:
            center_lat = Config.DEFAULT_LATITUDE
        if center_lon is None:
            center_lon = Config.DEFAULT_LONGITUDE
        
        # Create base map
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=Config.MAP_ZOOM_START,
            tiles='OpenStreetMap'
        )
        
        # Add user location marker
        folium.Marker(
            [center_lat, center_lon],
            popup="Your Location",
            tooltip="You are here",
            icon=folium.Icon(color='red', icon='user', prefix='fa')
        ).add_to(m)
        
        # Add hospital markers
        for hospital in hospitals:
            # Determine marker color based on relevance
            if hospital.get('relevance') == 'high':
                color = 'green'
                icon = 'star'
            else:
                color = 'blue'
                icon = 'plus-square'
            
            # Create popup content
            popup_html = f"""
            <div style="width: 250px; font-family: Arial, sans-serif;">
                <h4 style="margin: 0 0 10px 0; color: #2c3e50;">{hospital['name']}</h4>
                <p style="margin: 5px 0;"><b>Specialty:</b> {hospital['specialty']}</p>
                <p style="margin: 5px 0;"><b>Address:</b> {hospital['address']}</p>
                <p style="margin: 5px 0;"><b>Phone:</b> {hospital['phone']}</p>
                <p style="margin: 5px 0;"><b>Distance:</b> {hospital['distance_km']} km</p>
                <p style="margin: 5px 0;"><b>Rating:</b> {'⭐' * int(hospital['rating'])} ({hospital['rating']})</p>
                <p style="margin: 10px 0 0 0;">
                    <a href="{hospital['website']}" target="_blank" style="color: #3498db;">Visit Website</a>
                </p>
            </div>
            """
            
            folium.Marker(
                [hospital['latitude'], hospital['longitude']],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=hospital['name'],
                icon=folium.Icon(color=color, icon=icon, prefix='fa')
            ).add_to(m)
        
        # Add measure control for distance measurement
        plugins.MeasureControl(position='topleft', primary_length_unit='kilometers').add_to(m)
        
        # Fit map to show all markers
        if hospitals:
            coords = [[h['latitude'], h['longitude']] for h in hospitals]
            coords.append([center_lat, center_lon])
            m.fit_bounds(coords)
        
        return m
    
    def get_hospital_summary(self, hospitals: list) -> dict:
        """
        Get summary statistics about found hospitals
        
        Args:
            hospitals: List of hospital dictionaries
            
        Returns:
            dict: Summary information
        """
        if not hospitals:
            return {
                'total': 0,
                'high_relevance': 0,
                'avg_distance': 0,
                'avg_rating': 0
            }
        
        high_relevance_count = sum(1 for h in hospitals if h.get('relevance') == 'high')
        avg_distance = sum(h['distance_km'] for h in hospitals) / len(hospitals)
        avg_rating = sum(h['rating'] for h in hospitals) / len(hospitals)
        
        return {
            'total': len(hospitals),
            'high_relevance': high_relevance_count,
            'avg_distance': round(avg_distance, 2),
            'avg_rating': round(avg_rating, 2)
        }

