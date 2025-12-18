import React from 'react';

export function BlueprintViewer({ blueprint, onExecute, isExecuting }) {
    if (!blueprint) {
        return (
            <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-gray-50 to-purple-50/30 rounded-xl border-2 border-dashed border-gray-300">
                <div className="text-center">
                    <svg className="w-16 h-16 mx-auto text-gray-400 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                    </svg>
                    <p className="text-gray-500 font-medium">Generated blueprint will appear here</p>
                    <p className="text-sm text-gray-400 mt-2">Enter a scenario and click Generate</p>
                </div>
            </div>
        );
    }

    return (
        <div className="w-full h-full flex flex-col bg-gradient-to-br from-white to-indigo-50/30 border border-gray-200 rounded-xl overflow-hidden shadow-lg text-black">
            <div className="bg-gradient-to-r from-indigo-600 to-purple-600 px-6 py-4 flex justify-between items-center">
                <div>
                    <h3 className="font-bold text-white text-lg">Generated Data Blueprint</h3>
                    <p className="text-xs text-indigo-100 mt-1">AI-generated test data structure</p>
                </div>
                <div className="flex gap-2">
                    <span className="text-xs bg-white/20 text-white px-3 py-1 rounded-full font-bold backdrop-blur-sm">Draft</span>
                    {blueprint.execution_order && blueprint.execution_order.length > 1 && (
                        <span className="text-xs bg-amber-500 text-white px-3 py-1 rounded-full font-bold">Relational</span>
                    )}
                </div>
            </div>

            <div className="flex-1 overflow-y-auto p-6 min-h-0">
                <p className="text-gray-600 mb-4 italic">"{blueprint.summary}"</p>

                {blueprint.execution_order && (
                    <div className="mb-6 bg-amber-50 p-4 rounded-lg border border-amber-100">
                        <label className="text-[10px] font-black uppercase tracking-widest text-amber-700 block mb-2">Execution Order</label>
                        <div className="flex items-center gap-2">
                            {blueprint.execution_order.map((obj, i) => (
                                <React.Fragment key={i}>
                                    <span className="bg-white border border-amber-200 px-3 py-1 rounded-md text-xs font-bold text-amber-800 shadow-sm">
                                        {obj}
                                    </span>
                                    {i < blueprint.execution_order.length - 1 && (
                                        <svg className="w-4 h-4 text-amber-300" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M9 5l7 7-7 7"></path></svg>
                                    )}
                                </React.Fragment>
                            ))}
                        </div>
                    </div>
                )}

                <div className="space-y-4 mb-6">
                    {blueprint.objects.map((obj, idx) => (
                        <div key={idx} className="border border-gray-200 rounded-lg p-4 bg-white hover:shadow-lg transition-all hover:border-indigo-300">
                            <div className="flex justify-between items-center mb-2">
                                <div className="flex items-center gap-2">
                                    <span className="bg-blue-100 text-blue-800 text-xs font-bold px-2 py-1 rounded uppercase">{obj.type}</span>
                                    <span className="text-sm text-gray-500 font-medium">x {obj.count} records</span>
                                </div>
                                {blueprint.execution_order?.indexOf(obj.type) === 0 && (
                                    <span className="text-[10px] font-bold text-green-600 bg-green-50 px-2 py-0.5 rounded-full uppercase tracking-tighter">Root Parent</span>
                                )}
                            </div>
                            <div className="bg-gray-900 rounded-md p-3 overflow-x-auto">
                                <pre className="text-xs text-green-400 font-mono">
                                    {JSON.stringify(obj.fields, (key, value) => {
                                        if (typeof value === 'string' && value.includes('{{') && value.includes('.Id}}')) {
                                            return `🔗 ${value}`;
                                        }
                                        return value;
                                    }, 2)}
                                </pre>
                            </div>
                        </div>
                    ))}
                </div>

            </div>

            {/* Fixed Footer */}
            <div className="border-t border-gray-200 bg-gray-50 px-6 py-4 flex justify-end gap-3">
                <button
                    onClick={() => window.location.reload()}
                    className="text-gray-600 hover:text-gray-900 text-sm font-medium px-4 py-2 rounded-lg hover:bg-gray-100 transition-all"
                    disabled={isExecuting}
                >
                    Clear
                </button>
                <button
                    onClick={() => onExecute(blueprint)}
                    disabled={isExecuting}
                    className={`bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 text-white px-8 py-3 rounded-xl text-sm font-bold shadow-lg hover:shadow-xl flex items-center gap-2 transition-all ${isExecuting ? 'opacity-50 cursor-wait' : ''}`}
                >
                    {isExecuting ? (
                        <>
                            <svg className="animate-spin h-5 w-5 text-white" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                            Executing...
                        </>
                    ) : (
                        <>
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>
                            </svg>
                            Execute Blueprint
                        </>
                    )}
                </button>
            </div>
        </div>
    );
}
