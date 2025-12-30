import React, { useState, useRef } from 'react';
import { Upload, X, AlertCircle, FileText, CheckCircle, Download, Activity } from 'lucide-react';
import axios from 'axios';
import { jsPDF } from "jspdf";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

const Analysis = () => {
    const [file, setFile] = useState(null);
    const [preview, setPreview] = useState(null);
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const [additionalContext, setAdditionalContext] = useState('');
    const fileInputRef = useRef(null);

    const handleFileChange = (e) => {
        const selectedFile = e.target.files[0];
        if (selectedFile) {
            setFile(selectedFile);
            setPreview(URL.createObjectURL(selectedFile));
            setResult(null); // Clear previous results
            setError(null);
        }
    };

    const clearFile = () => {
        setFile(null);
        setPreview(null);
        setResult(null);
        setAdditionalContext('');
        if (fileInputRef.current) fileInputRef.current.value = '';
    };

    const analyzeImage = async () => {
        if (!file) return;

        setLoading(true);
        setError(null);
        const formData = new FormData();
        formData.append('file', file);
        if (additionalContext) formData.append('context', additionalContext);

        try {
            const response = await axios.post('http://localhost:8000/api/analyze', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            setResult(response.data);
        } catch (err) {
            console.error("Analysis Error:", err);
            setError(err.response?.data?.detail || "Analysis failed. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    const generatePDF = () => {
        if (!result) return;
        const doc = new jsPDF();

        // Header
        doc.setFontSize(22);
        doc.setTextColor(40, 40, 40);
        doc.text("DermAI Medical Report", 20, 20);

        doc.setFontSize(12);
        doc.setTextColor(100, 100, 100);
        doc.text(`Date: ${new Date().toLocaleDateString()}`, 20, 30);
        doc.text(`Scan ID: #${Math.floor(Math.random() * 10000)}`, 20, 36);

        // Line
        doc.setDrawColor(200, 200, 200);
        doc.line(20, 45, 190, 45);

        // Results
        const analysis = result.analysis;
        const condition = analysis.conditions?.[0] || {};

        doc.setFontSize(16);
        doc.setTextColor(0, 0, 0);
        doc.text("Diagnosis Results", 20, 60);

        doc.setFontSize(12);
        doc.setFont("helvetica", "bold");
        doc.text("Detected Condition:", 20, 75);
        doc.setFont("helvetica", "normal");
        doc.text(condition.name || "Unknown", 70, 75);

        doc.setFont("helvetica", "bold");
        doc.text("Confidence Score:", 20, 85);
        doc.setFont("helvetica", "normal");
        doc.text(`${condition.confidence ? Math.round(condition.confidence * 100) : 0}%`, 70, 85);

        doc.setFont("helvetica", "bold");
        doc.text("Severity Assessment:", 20, 95);
        doc.setFont("helvetica", "normal");
        doc.text(analysis.severity_assessment || "N/A", 70, 95);

        // Description
        doc.setFont("helvetica", "bold");
        doc.text("Clinical Description:", 20, 110);
        doc.setFont("helvetica", "normal");
        const descLines = doc.splitTextToSize(condition.description || "No description available.", 170);
        doc.text(descLines, 20, 120);

        // Recommendations
        const nextY = 120 + (descLines.length * 7) + 10;
        doc.setFont("helvetica", "bold");
        doc.text("Recommended Actions:", 20, nextY);
        doc.setFont("helvetica", "normal");

        if (analysis.recommendations) {
            let currentY = nextY + 10;
            analysis.recommendations.forEach((rec) => {
                const recLines = doc.splitTextToSize(`• ${rec}`, 170);
                doc.text(recLines, 20, currentY);
                currentY += (recLines.length * 7);
            });
            nextY = currentY; // Update nextY for the next section
        }

        // Medication Plan
        if (analysis.medication_plan && analysis.medication_plan.length > 0) {
            const medY = nextY + 10;
            doc.setFont("helvetica", "bold");
            doc.text("Medication Plan:", 20, medY);
            doc.setFont("helvetica", "normal");

            let currentY = medY + 10;
            analysis.medication_plan.forEach((med) => {
                const medText = `${med.medication} (${med.purpose}): ${med.dose}`;
                const medLines = doc.splitTextToSize(`• ${medText}`, 170);
                doc.text(medLines, 20, currentY);
                currentY += (medLines.length * 7);
            });
        }

        // Disclaimer
        doc.setFontSize(10);
        doc.setTextColor(150, 150, 150);
        doc.text("Disclaimer: This report is generated by AI and should not perform as a substitute for professional medical advice.", 20, 280);

        doc.save("derm-ai-report.pdf");
    };

    // Prepare Chart Data
    const chartData = result?.analysis?.conditions?.[0] ? [
        { name: 'Confidence', value: Math.round((result.analysis.conditions[0].confidence || 0) * 100) },
        { name: 'Average', value: 85 }, // Mock benchmark
    ] : [];

    return (
        <div className="p-8 max-w-6xl mx-auto animate-fade-in pb-20">
            <div className="mb-8">
                <h2 className="text-3xl font-bold text-slate-800">AI Diagnosis</h2>
                <p className="text-slate-500 mt-2">Advanced multi-modal analysis for skin and eye conditions.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Upload Section */}
                <div className="bg-white p-8 rounded-3xl border border-slate-100 shadow-sm h-fit">
                    <div
                        onClick={() => fileInputRef.current?.click()}
                        className={`border-2 border-dashed rounded-2xl h-80 flex flex-col items-center justify-center cursor-pointer transition-all duration-300 relative overflow-hidden ${preview ? 'border-brand-300 bg-brand-50/30' : 'border-slate-200 hover:border-brand-400 hover:bg-slate-50'
                            }`}
                    >
                        {preview ? (
                            <>
                                <img src={preview} alt="Preview" className="w-full h-full object-contain p-4" />
                                <button
                                    onClick={(e) => { e.stopPropagation(); clearFile(); }}
                                    className="absolute top-4 right-4 p-2 bg-white/80 backdrop-blur rounded-full hover:bg-red-50 hover:text-red-500 transition-colors shadow-sm"
                                >
                                    <X className="w-5 h-5" />
                                </button>
                            </>
                        ) : (
                            <>
                                <div className="w-20 h-20 bg-brand-50 rounded-full flex items-center justify-center mb-6">
                                    <Upload className="w-10 h-10 text-brand-500" />
                                </div>
                                <h3 className="text-xl font-bold text-slate-700 mb-2">Upload Image</h3>
                                <p className="text-slate-400 text-center max-w-xs mb-6">
                                    Drag & drop or click to select a clear photo of the affected area
                                </p>
                                <button className="px-6 py-2.5 bg-brand-600 text-white rounded-xl font-semibold shadow-lg shadow-brand-500/20">
                                    Select File
                                </button>
                            </>
                        )}
                        <input
                            type="file"
                            ref={fileInputRef}
                            className="hidden"
                            accept="image/*"
                            onChange={handleFileChange}
                        />
                    </div>

                    <div className="mt-6 space-y-4">
                        <div>
                            <label className="text-sm font-semibold text-slate-700 mb-2 block">Additional Context (Optional)</label>
                            <textarea
                                value={additionalContext}
                                onChange={(e) => setAdditionalContext(e.target.value)}
                                placeholder="Describe symptoms, duration, or pain level..."
                                className="w-full p-4 bg-slate-50 border border-slate-200 rounded-xl focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 outline-none resize-none h-32 text-sm"
                            />
                        </div>

                        <button
                            onClick={analyzeImage}
                            disabled={!file || loading}
                            className={`w-full py-4 rounded-xl font-bold text-lg shadow-lg flex items-center justify-center gap-2 transition-all ${!file
                                ? 'bg-slate-100 text-slate-400 cursor-not-allowed'
                                : 'bg-gradient-to-r from-brand-600 to-brand-500 text-white hover:shadow-brand-500/25 active:scale-[0.99]'
                                }`}
                        >
                            {loading ? (
                                <>
                                    <div className="w-6 h-6 border-3 border-white/30 border-t-white rounded-full animate-spin" />
                                    Analyzing...
                                </>
                            ) : (
                                "Run Analysis"
                            )}
                        </button>

                        {error && (
                            <div className="p-4 bg-red-50 text-red-600 rounded-xl flex items-center gap-3 text-sm animate-fade-in">
                                <AlertCircle className="w-5 h-5 shrink-0" />
                                {error}
                            </div>
                        )}
                    </div>
                </div>

                {/* Results Section */}
                {result && (
                    <div className="space-y-6 animate-slide-up">
                        <div className="bg-white p-8 rounded-3xl border border-slate-100 shadow-sm relative overflow-hidden">
                            <div className="absolute top-0 right-0 p-6 opacity-10">
                                <FileText className="w-40 h-40 transform rotate-12" />
                            </div>

                            <div className="relative z-10">
                                <span className="bg-green-100 text-green-700 text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wide mb-4 inline-block">
                                    Analysis Complete
                                </span>

                                <h2 className="text-3xl font-bold text-slate-800 mb-6 flex items-center gap-3">
                                    {result.analysis?.conditions?.[0]?.name || "Unknown Condition"}
                                    <CheckCircle className="w-8 h-8 text-green-500" />
                                </h2>

                                <div className="grid grid-cols-2 gap-4 mb-8">
                                    <div className="p-4 bg-slate-50 rounded-2xl">
                                        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Severity</p>
                                        <p className="text-lg font-semibold text-slate-700">
                                            {result.analysis?.severity_assessment || "N/A"}
                                        </p>
                                    </div>
                                    <div className="p-4 bg-slate-50 rounded-2xl">
                                        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Modality</p>
                                        <p className="text-lg font-semibold text-slate-700 capitalize">
                                            {result.modality || "General"}
                                        </p>
                                    </div>
                                </div>

                                <div className="mb-8">
                                    <h4 className="font-bold text-slate-800 mb-2 flex items-center gap-2">
                                        <Activity className="w-4 h-4 text-brand-500" /> Confidence Score
                                    </h4>
                                    <div className="h-48 w-full bg-slate-50 rounded-2xl p-4">
                                        <ResponsiveContainer width="100%" height="100%">
                                            <BarChart data={chartData} layout="vertical">
                                                <XAxis type="number" domain={[0, 100]} hide />
                                                <YAxis dataKey="name" type="category" width={80} tick={{ fontSize: 12 }} />
                                                <Tooltip cursor={{ fill: 'transparent' }} />
                                                <Bar dataKey="value" barSize={20} radius={[0, 10, 10, 0]}>
                                                    {chartData.map((entry, index) => (
                                                        <Cell key={`cell-${index}`} fill={index === 0 ? '#3b82f6' : '#cbd5e1'} />
                                                    ))}
                                                </Bar>
                                            </BarChart>
                                        </ResponsiveContainer>
                                    </div>
                                </div>

                                <div className="prose prose-sm text-slate-600 mb-8">
                                    <h4 className="font-bold text-slate-800 mb-2">Description</h4>
                                    <p>{result.analysis?.conditions?.[0]?.description || result.analysis?.description || "No description available."}</p>
                                </div>

                                {result.analysis?.recommendations && (
                                    <div className="bg-brand-50 p-6 rounded-2xl mb-8">
                                        <h4 className="font-bold text-brand-800 mb-3">Recommendations & Prevention</h4>
                                        <ul className="space-y-2">
                                            {result.analysis.recommendations.map((rec, idx) => (
                                                <li key={idx} className="flex items-start gap-2 text-brand-700 text-sm">
                                                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-brand-500 shrink-0" />
                                                    {rec}
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                )}

                                {result.analysis?.medication_plan && result.analysis.medication_plan.length > 0 && (
                                    <div className="bg-blue-50 p-6 rounded-2xl mb-8">
                                        <h4 className="font-bold text-blue-800 mb-3">Medication Plan</h4>
                                        <ul className="space-y-3">
                                            {result.analysis.medication_plan.map((med, idx) => (
                                                <li key={idx} className="text-blue-900 text-sm border-l-4 border-blue-400 pl-3">
                                                    <div className="font-bold">{med.medication}</div>
                                                    <div className="text-blue-700 text-xs uppercase tracking-wide mt-1">{med.purpose}</div>
                                                    <div className="mt-1">{med.dose}</div>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                )}

                                <button
                                    onClick={generatePDF}
                                    className="w-full py-3 bg-slate-900 text-white rounded-xl font-bold shadow-lg hover:bg-slate-800 transition-all flex items-center justify-center gap-2"
                                >
                                    <Download className="w-5 h-5" />
                                    Download Complete Report (PDF)
                                </button>
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
};

export default Analysis;
