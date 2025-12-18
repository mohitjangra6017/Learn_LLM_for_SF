import React from 'react';

export function MetadataViewer({ metadata, loading }) {
    if (loading) {
        return <p className="text-center text-gray-500 animate-pulse">Fetching Org Metadata...</p>;
    }

    if (!metadata) {
        return null;
    }

    return (
        <div className="w-full h-full flex flex-col bg-gradient-to-br from-gray-50 to-indigo-50/30 p-6 rounded-xl border border-gray-200 shadow-sm">
            <div className="flex items-center justify-between mb-4 pb-4 border-b border-gray-200">
                <div>
                    <h3 className="font-bold text-lg text-gray-800">Object Metadata</h3>
                    <p className="text-xs text-gray-500 mt-1">Salesforce org schema information</p>
                </div>
                <span className="bg-green-100 text-green-800 text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wider">Active</span>
            </div>

            <div className="space-y-4 mb-4">
                <div className="bg-white p-3 rounded-lg border border-gray-100">
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Object Label</p>
                    <p className="text-sm font-semibold text-gray-900">{metadata.label || 'Unknown'}</p>
                </div>
                <div className="bg-white p-3 rounded-lg border border-gray-100">
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">API Name</p>
                    <p className="text-sm font-mono text-indigo-600">{metadata.name || 'Unknown'}</p>
                </div>
            </div>

            <div className="flex-1 min-h-0 flex flex-col">
                <div className="flex items-center justify-between mb-3">
                    <p className="text-xs font-bold text-gray-700 uppercase tracking-wide">
                        Fields ({metadata.fields ? metadata.fields.length : 0})
                    </p>
                    {metadata.validationRules && metadata.validationRules.length > 0 && (
                        <span className="bg-amber-100 text-amber-700 text-[10px] font-bold px-2 py-0.5 rounded-full">
                            {metadata.validationRules.length} Rules
                        </span>
                    )}
                </div>
                <div className="flex-1 overflow-y-auto bg-gray-900 rounded-lg p-4 font-mono text-xs border border-gray-700">
                    {metadata.fields && metadata.fields.length > 0 ? (
                        <div className="space-y-2">
                            {metadata.fields.map(f => (
                                <div key={f.name} className="flex items-start gap-2 group hover:bg-gray-800 p-1 rounded -ml-1">
                                    <span className="text-green-400 font-semibold shrink-0">{f.name}</span>
                                    <span className="text-gray-500">→</span>
                                    <span className="text-blue-400">{f.type}</span>
                                    {!f.nillable && (
                                        <span className="text-red-400 text-[10px] bg-red-900/30 px-1 rounded">Required</span>
                                    )}
                                    {f.picklistValues && f.picklistValues.length > 0 && (
                                        <span className="text-purple-400 text-[10px] bg-purple-900/30 px-1 rounded">
                                            {f.picklistValues.length} options
                                        </span>
                                    )}
                                </div>
                            ))}
                        </div>
                    ) : (
                        <span className="text-gray-400">No fields found</span>
                    )}
                </div>
            </div>
        </div>
    );
}
