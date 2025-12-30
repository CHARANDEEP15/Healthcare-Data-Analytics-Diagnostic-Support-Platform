import React from 'react';
import { LayoutDashboard, Stethoscope, MessageSquare, MapPin, Activity, LogOut } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs) {
    return twMerge(clsx(inputs));
}

const Sidebar = ({ activeTab, setActiveTab }) => {
    const menuItems = [
        { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { id: 'analysis', label: 'AI Diagnosis', icon: Stethoscope },
        { id: 'chat', label: 'AI Consultant', icon: MessageSquare },
        { id: 'hospitals', label: 'Find Care', icon: MapPin },
    ];

    return (
        <div className="w-64 bg-white h-screen border-r border-slate-100 flex flex-col fixed left-0 top-0">
            <div className="p-6 flex items-center gap-3">
                <div className="w-10 h-10 bg-gradient-to-tr from-brand-600 to-brand-400 rounded-xl flex items-center justify-center shadow-lg shadow-brand-500/20">
                    <Activity className="text-white w-6 h-6" />
                </div>
                <div>
                    <h1 className="font-bold text-slate-800 text-lg leading-tight">DermAI</h1>
                    <p className="text-xs text-slate-400 font-medium">Medical Assistant</p>
                </div>
            </div>

            <div className="flex-1 px-4 py-4 space-y-1">
                <p className="px-4 text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Menu</p>
                {menuItems.map((item) => {
                    const Icon = item.icon;
                    const isActive = activeTab === item.id;
                    return (
                        <button
                            key={item.id}
                            onClick={() => setActiveTab(item.id)}
                            className={cn(
                                "w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 group",
                                isActive
                                    ? "bg-brand-50 text-brand-600 font-semibold shadow-sm"
                                    : "text-slate-500 hover:bg-slate-50 hover:text-slate-700"
                            )}
                        >
                            <Icon className={cn("w-5 h-5", isActive ? "text-brand-600" : "text-slate-400 group-hover:text-slate-600")} />
                            {item.label}
                        </button>
                    );
                })}
            </div>

            <div className="p-4 border-t border-slate-100">
                <div className="p-4 border-t border-slate-800">
                    <button className="flex items-center gap-3 text-slate-400 hover:text-white transition-colors w-full px-4 py-2 rounded-xl hover:bg-slate-800/50">
                        <LogOut className="w-5 h-5" />
                        <span className="font-medium">Sign Out</span>
                    </button>
                </div>
            </div>
        </div>
    );
};

export default Sidebar;
