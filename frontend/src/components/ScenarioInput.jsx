import React, { useState } from 'react';

export function ScenarioInput({ onGenerate, loading, hasTemplate }) {
    const [prompt, setPrompt] = useState("");

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!prompt.trim()) return;
        onGenerate(prompt);
    };

    return (
        <div className="flex flex-col gap-4 bg-white p-6 rounded-xl border border-gray-200 shadow-sm transition-all hover:shadow-md">
            <div className="flex justify-between items-center mb-2">
                <label className="text-gray-700 font-bold text-sm uppercase tracking-wider">Describe Data Scenario</label>
                {hasTemplate && (
                    <span className="flex items-center gap-1.5 text-[10px] font-black bg-purple-100 text-purple-700 px-3 py-1 rounded-full uppercase tracking-widest animate-pulse">
                        <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path d="M5 4a2 2 0 012-2h6a2 2 0 012 2v14l-5-2.5L5 18V4z"></path></svg>
                        Template Active
                    </span>
                )}
            </div>
            <form onSubmit={handleSubmit} className="flex flex-col gap-4">
                <textarea
                    className="w-full p-4 border border-gray-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent outline-none transition-all resize-none h-[140px] text-black"
                    placeholder="e.g. Create 2 Enterprise Accounts with Billing in CA..."
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    disabled={loading}
                />
                <button
                    type="submit"
                    disabled={loading || !prompt.trim()}
                    className={`w-full py-3 rounded-xl font-bold text-sm uppercase tracking-widest transition-all shadow-lg shrink-0 ${loading
                            ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                            : 'bg-indigo-600 hover:bg-indigo-700 text-white shadow-indigo-100 hover:shadow-indigo-200'
                        }`}
                >
                    {loading ? (
                        <span className="flex items-center justify-center gap-2">
                            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                            Generating...
                        </span>
                    ) : (
                        'Generate Blueprint'
                    )}
                </button>
            </form>
        </div>
    );
}
