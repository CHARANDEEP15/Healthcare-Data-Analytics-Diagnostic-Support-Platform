import React, { useState, useEffect } from 'react';
import { Activity, Users, AlertCircle, TrendingUp, Calendar, RefreshCcw } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import axios from 'axios';

const chartData = [
    { name: 'Mon', value: 4 },
    { name: 'Tue', value: 3 },
    { name: 'Wed', value: 7 },
    { name: 'Thu', value: 5 },
    { name: 'Fri', value: 8 },
    { name: 'Sat', value: 12 },
    { name: 'Sun', value: 9 },
];

const StatCard = ({ title, value, change, icon: Icon, color }) => (
    <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex justify-between items-start mb-4">
            <div className={`p-3 rounded-xl ${color}`}>
                <Icon className="w-6 h-6 text-white" />
            </div>
            <span className="text-xs font-medium bg-green-50 text-green-600 px-2 py-1 rounded-full">{change}</span>
        </div>
        <h3 className="text-slate-500 text-sm font-medium">{title}</h3>
        <p className="text-2xl font-bold text-slate-800 mt-1">{value}</p>
    </div>
);

const Dashboard = () => {
    const [stats, setStats] = useState({
        total_scans: 0,
        conditions_detected: 0,
        active_users: 1,
        recent_activity: []
    });
    const [loading, setLoading] = useState(true);

    const fetchStats = async () => {
        try {
            const response = await axios.get('http://localhost:8000/api/stats');
            setStats(response.data);
            setLoading(false);
        } catch (error) {
            console.error("Failed to fetch stats:", error);
        }
    };

    useEffect(() => {
        fetchStats();
        // Poll every 5 seconds for real-time updates
        const interval = setInterval(fetchStats, 5000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="p-8 space-y-8 animate-fade-in">
            <div className="flex justify-between items-end">
                <div>
                    <h2 className="text-2xl font-bold text-slate-800">Overview</h2>
                    <p className="text-slate-500">Welcome back! Here's your health summary.</p>
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-400">
                    <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                    Live Updates Active
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <StatCard
                    title="Total Scans"
                    value={stats.total_scans}
                    change="+12%"
                    icon={Activity}
                    color="bg-blue-500"
                />
                <StatCard
                    title="Conditions Detect"
                    value={stats.conditions_detected}
                    change="+2%"
                    icon={AlertCircle}
                    color="bg-indigo-500"
                />
                <StatCard
                    title="Recovery Rate"
                    value="92%"
                    change="+5%"
                    icon={TrendingUp}
                    color="bg-emerald-500"
                />
                <StatCard
                    title="Appointments"
                    value="3"
                    change="Upcoming"
                    icon={Calendar}
                    color="bg-orange-500"
                />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
                    <h3 className="text-lg font-bold text-slate-800 mb-6">Health Trends</h3>
                    <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={chartData}>
                                <defs>
                                    <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                <Tooltip
                                    contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                                />
                                <Area type="monotone" dataKey="value" stroke="#0ea5e9" strokeWidth={3} fillOpacity={1} fill="url(#colorValue)" />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
                    <h3 className="text-lg font-bold text-slate-800 mb-4 flex justify-between items-center">
                        Recent Activity
                        <RefreshCcw className="w-4 h-4 text-slate-300 cursor-pointer hover:text-slate-500 hover:rotate-180 transition-all" onClick={fetchStats} />
                    </h3>
                    <div className="space-y-4">
                        {stats.recent_activity.length === 0 ? (
                            <p className="text-sm text-slate-400 text-center py-4">No recent activity.</p>
                        ) : (
                            stats.recent_activity.map((activity, i) => (
                                <div key={i} className="flex items-center gap-4 p-3 hover:bg-slate-50 rounded-xl transition-colors cursor-pointer animate-slide-up">
                                    <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-xs">
                                        {activity.type === 'scan' ? 'IMG' : 'MSG'}
                                    </div>
                                    <div className="flex-1">
                                        <h4 className="text-sm font-semibold text-slate-700">{activity.name}</h4>
                                        <p className="text-xs text-slate-400">{activity.time}</p>
                                    </div>
                                    <div className="text-xs font-medium text-emerald-600 bg-emerald-50 px-2 py-1 rounded-full">
                                        {activity.status}
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                    <button className="w-full mt-6 py-3 rounded-xl border border-slate-200 text-sm font-medium text-slate-600 hover:bg-slate-50 transition-colors">
                        View All History
                    </button>
                </div>
            </div>
        </div>
    );
};


export default Dashboard;
