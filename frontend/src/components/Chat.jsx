import React, { useState, useRef, useEffect } from 'react';
import { Send, User, Sparkles, Loader2 } from 'lucide-react';
import axios from 'axios';
import { clsx } from 'clsx';

const Chat = () => {
    const [messages, setMessages] = useState([
        { role: 'model', content: "Hello! I'm your AI Medical Assistant. How can I help you with your skin or eye health today?" }
    ]);
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const scrollRef = useRef(null);

    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [messages]);

    const handleSend = async (e) => {
        e.preventDefault();
        if (!input.trim() || isLoading) return;

        const userMsg = { role: 'user', content: input };
        setMessages(prev => [...prev, userMsg]);
        setInput('');
        setIsLoading(true);

        try {
            // Connect to FastAPI backend
            // History format expectation: list of {role, content}
            // Note: backend expects 'history' as field in request
            const historyForApi = messages.map(m => ({ role: m.role, content: m.content }));

            const response = await axios.post('http://localhost:8000/api/chat', {
                message: userMsg.content,
                history: historyForApi
            });

            setMessages(prev => [...prev, { role: 'model', content: response.data.response }]);
        } catch (error) {
            console.error("Chat error:", error);
            setMessages(prev => [...prev, { role: 'model', content: "I'm sorry, I'm having trouble connecting to the server right now. Please try again." }]);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="h-[calc(100vh-2rem)] flex flex-col bg-white rounded-2xl shadow-sm border border-slate-100 overflow-hidden m-4">
            {/* Header */}
            <div className="p-4 border-b border-slate-100 flex items-center gap-3 bg-slate-50/50">
                <div className="w-10 h-10 bg-brand-100 rounded-full flex items-center justify-center">
                    <Sparkles className="w-5 h-5 text-brand-600" />
                </div>
                <div>
                    <h3 className="font-bold text-slate-800">AI Consultant</h3>
                    <p className="text-xs text-slate-500 flex items-center gap-1">
                        <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                        Online
                    </p>
                </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-6" ref={scrollRef}>
                {messages.map((msg, idx) => {
                    const isUser = msg.role === 'user';
                    return (
                        <div key={idx} className={clsx("flex gap-4 max-w-[85%]", isUser ? "ml-auto flex-row-reverse" : "")}>
                            <div className={clsx(
                                "w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center mt-1",
                                isUser ? "bg-slate-200" : "bg-brand-600"
                            )}>
                                {isUser ? <User className="w-4 h-4 text-slate-600" /> : <Sparkles className="w-4 h-4 text-white" />}
                            </div>
                            <div className={clsx(
                                "p-4 rounded-2xl text-sm leading-relaxed shadow-sm",
                                isUser ? "bg-slate-100 text-slate-800 rounded-tr-none" : "bg-white border border-slate-100 text-slate-700 rounded-tl-none"
                            )}>
                                {/* Simple Markdown Rendering Support could be added here */}
                                {msg.content.split('\n').map((line, i) => (
                                    <p key={i} className={i > 0 ? "mt-2" : ""}>{line}</p>
                                ))}
                            </div>
                        </div>
                    );
                })}

                {isLoading && (
                    <div className="flex gap-4 max-w-[85%]">
                        <div className="w-8 h-8 rounded-full bg-brand-600 flex-shrink-0 flex items-center justify-center mt-1">
                            <Loader2 className="w-4 h-4 text-white animate-spin" />
                        </div>
                        <div className="bg-white border border-slate-100 p-4 rounded-2xl rounded-tl-none shadow-sm">
                            <div className="flex gap-1">
                                <span className="w-2 h-2 bg-slate-300 rounded-full animate-bounce"></span>
                                <span className="w-2 h-2 bg-slate-300 rounded-full animate-bounce delay-100"></span>
                                <span className="w-2 h-2 bg-slate-300 rounded-full animate-bounce delay-200"></span>
                            </div>
                        </div>
                    </div>
                )}
            </div>

            {/* Input */}
            <div className="p-4 bg-white border-t border-slate-100">
                <form onSubmit={handleSend} className="relative">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Ask anything about symptoms, conditions, or treatments..."
                        className="w-full pl-4 pr-12 py-3.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all text-sm"
                    />
                    <button
                        type="submit"
                        disabled={!input.trim() || isLoading}
                        className="absolute right-2 top-2 p-1.5 bg-brand-600 text-white rounded-lg hover:bg-brand-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                    >
                        <Send className="w-5 h-5" />
                    </button>
                </form>
                <p className="text-center text-[10px] text-slate-400 mt-2">
                    AI can make mistakes. Always consult a real doctor for medical decisions.
                </p>
            </div>
        </div>
    );
};

export default Chat;
