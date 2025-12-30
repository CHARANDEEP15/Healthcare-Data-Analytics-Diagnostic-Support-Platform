import React, { useState, useEffect } from 'react';
import { MapPin, Phone, Star, Navigation } from 'lucide-react';
import axios from 'axios';

// Note: In a real app we would use Google Maps / Leaflet. 
// For this interface, we will show the list and mock the map visualization for speed, 
// unless we install react-leaflet and leaflet CSS (which adds complexity).
// We will focus on the premium list UI as designed.

const Hospitals = () => {
    const [hospitals, setHospitals] = useState([]);
    const [summary, setSummary] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchHospitals();
    }, []);

    const fetchHospitals = async () => {
        try {
            setLoading(true); // Set loading to true at the start of the fetch operation
            // Mock user location for demo - San Francisco
            const lat = 37.7749;
            const lon = -122.4194;

            const response = await axios.get(`http://localhost:8000/api/hospitals?lat=${lat}&lon=${lon}`);
            setHospitals(response.data.hospitals);
            setSummary(response.data.summary);
        } catch (error) {
            console.error("Failed to fetch hospitals:", error);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="p-8 h-[calc(100vh-2rem)] flex flex-col animate-fade-in">
            <div className="flex justify-between items-end mb-6">
                <div>
                    <h2 className="text-2xl font-bold text-slate-800">Nearby Specialists</h2>
                    <p className="text-slate-500">Found {summary?.total || 0} dermatology clinics in your area.</p>
                </div>
                <div className="flex gap-2">
                    <button className="px-4 py-2 bg-white border border-slate-200 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-50 shadow-sm">
                        Filter
                    </button>
                    <button className="px-4 py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 shadow-sm shadow-brand-500/20">
                        View Map
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1 overflow-hidden">
                {/* Hospital List */}
                <div className="lg:col-span-1 overflow-y-auto pr-2 space-y-4">
                    {loading ? (
                        [1, 2, 3].map(i => (
                            <div key={i} className="h-32 bg-slate-100 rounded-2xl animate-pulse" />
                        ))
                    ) : (
                        hospitals.map((hospital, idx) => (
                            <div
                                key={hospital.id}
                                className="bg-white p-5 rounded-2xl border border-slate-100 shadow-sm hover:shadow-md hover:border-brand-200 transition-all cursor-pointer group"
                            >
                                <div className="flex justify-between items-start mb-2">
                                    <h3 className="font-bold text-slate-800 group-hover:text-brand-600 transition-colors">
                                        {hospital.name}
                                    </h3>
                                    <span className="flex items-center gap-1 text-xs font-bold bg-yellow-50 text-yellow-600 px-2 py-1 rounded-full">
                                        <Star className="w-3 h-3 fill-yellow-500 text-yellow-500" />
                                        {hospital.rating}
                                    </span>
                                </div>

                                <p className="text-sm text-slate-500 mb-3 flex items-center gap-2">
                                    <MapPin className="w-3.5 h-3.5" />
                                    {hospital.address}
                                </p>

                                <div className="flex items-center gap-3 mt-4">
                                    <span className="text-xs font-medium text-brand-600 bg-brand-50 px-2 py-1 rounded-md">
                                        {hospital.specialty}
                                    </span>
                                    <span className="text-xs text-slate-400">
                                        {hospital.distance_km?.toFixed(1)} km
                                    </span>
                                </div>

                                <div className="mt-4 pt-4 border-t border-slate-50 flex gap-2">
                                    <a
                                        href={`tel:${hospital.phone}`}
                                        className="flex-1 py-2 rounded-lg bg-slate-50 text-slate-600 text-xs font-bold flex items-center justify-center gap-2 hover:bg-slate-100 transition-colors"
                                    >
                                        <Phone className="w-3.5 h-3.5" /> Call
                                    </a>
                                    <a
                                        href={`https://maps.google.com/?q=${hospital.latitude},${hospital.longitude}`}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="flex-1 py-2 rounded-lg bg-brand-600 text-white text-xs font-bold flex items-center justify-center gap-2 hover:bg-brand-700 transition-colors shadow-sm shadow-brand-500/20"
                                    >
                                        <Navigation className="w-3.5 h-3.5" /> Directions
                                    </a>
                                </div>
                            </div>
                        ))
                    )}
                </div>

                {/* Mock Map View Area */}
                <div className="hidden lg:block lg:col-span-2 bg-slate-100 rounded-3xl overflow-hidden relative border border-slate-200">
                    {/* Placeholder for map - using an image or just a styled div */}
                    <div className="absolute inset-0 bg-[url('https://api.mapbox.com/styles/v1/mapbox/light-v10/static/-122.4194,37.7749,12,0/800x600?access_token=pk.eyJ1IjoiZGummIsImEiOiJja2FxcGExM3cwM3JkMnJ0YndkaG1jY3J0In0.C7X8k_q8_W5q5q5q5q5q')] bg-cover bg-center opacity-50 flex items-center justify-center">
                        <div className="text-slate-400 font-medium">Interactive Map Placeholder</div>
                    </div>

                    {/* Interactive pin simulation */}
                    {hospitals.slice(0, 3).map((h, i) => (
                        <div
                            key={h.id}
                            className="absolute w-10 h-10 bg-brand-600 rounded-full border-4 border-white shadow-xl flex items-center justify-center text-white font-bold transform -translate-x-1/2 -translate-y-1/2 hover:scale-110 transition-transform cursor-pointer"
                            style={{
                                top: `${40 + (i * 15)}%`,
                                left: `${40 + (i * 10)}%`
                            }}
                        >
                            {i + 1}
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
};

export default Hospitals;
