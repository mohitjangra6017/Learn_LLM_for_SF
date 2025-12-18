import React from 'react';

export function ExecutionHistory({ jobs, instanceUrl, onViewLogs, onCleanup }) {
    if (!jobs || jobs.length === 0) {
        return (
            <div className="bg-white rounded-2xl p-8 border border-gray-100 shadow-sm text-center">
                <p className="text-gray-500">No execution history yet.</p>
            </div>
        );
    }

    return (
        <div className="bg-white rounded-xl border border-gray-200 shadow-lg overflow-hidden text-black h-full flex flex-col">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center bg-gradient-to-r from-gray-50 to-indigo-50/30">
                <div>
                    <h3 className="font-bold text-gray-800 text-lg">Execution History</h3>
                    <p className="text-xs text-gray-500 mt-1">All data generation jobs and their status</p>
                </div>
                <span className="text-xs font-bold text-indigo-600 bg-indigo-100 px-4 py-2 rounded-full uppercase tracking-wider">{jobs.length} Jobs</span>
            </div>
            <div className="flex-1 overflow-auto">
                <table className="w-full text-left border-collapse">
                    <thead>
                        <tr className="text-xs font-bold text-gray-400 uppercase tracking-widest border-b border-gray-50">
                            <th className="px-6 py-4">ID</th>
                            <th className="px-6 py-4">Status</th>
                            <th className="px-6 py-4">Prompt</th>
                            <th className="px-6 py-4">Records</th>
                            <th className="px-6 py-4">Date</th>
                            <th className="px-6 py-4 text-right">Actions</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-50">
                        {jobs.map((job) => (
                            <tr key={job.id} className="hover:bg-gray-50 transition-colors group">
                                <td className="px-6 py-4 text-sm font-mono text-gray-400">#{job.id}</td>
                                <td className="px-6 py-4">
                                    <span className={`text-[10px] font-bold px-2 py-1 rounded-full uppercase tracking-tighter ${job.status === 'COMPLETED' ? 'bg-green-100 text-green-700' :
                                            job.status === 'FAILED' ? 'bg-red-100 text-red-700' :
                                                job.status === 'CLEANED_UP' ? 'bg-gray-100 text-gray-500' :
                                                    'bg-blue-100 text-blue-700 animate-pulse'
                                        }`}>
                                        {job.status}
                                    </span>
                                </td>
                                <td className="px-6 py-4 text-sm text-gray-600 truncate max-w-[200px]" title={job.prompt}>
                                    {job.prompt}
                                </td>
                                <td className="px-6 py-4 text-sm">
                                    {job.created_records?.length > 0 ? (
                                        <div className="flex flex-col gap-1">
                                            {job.created_records.map((rec, i) => {
                                                const recordUrl = instanceUrl ? `${instanceUrl}/${rec.id}` : null;
                                                return (
                                                    <div key={i} className="flex items-center gap-1 flex-wrap">
                                                        <span className="bg-indigo-50 text-indigo-600 px-1.5 py-0.5 rounded text-[10px] font-bold">
                                                            {rec.type}
                                                        </span>
                                                        {recordUrl ? (
                                                            <a
                                                                href={recordUrl}
                                                                target="_blank"
                                                                rel="noopener noreferrer"
                                                                className="text-[10px] font-mono text-indigo-600 hover:text-indigo-800 hover:underline cursor-pointer"
                                                                title={`Open ${rec.type} in Salesforce`}
                                                            >
                                                                {rec.id}
                                                            </a>
                                                        ) : (
                                                            <span className="text-[10px] font-mono text-gray-400">{rec.id}</span>
                                                        )}
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    ) : (
                                        <span className="text-gray-300">-</span>
                                    )}
                                </td>
                                <td className="px-6 py-4 text-sm text-gray-500">
                                    {new Date(job.created_at).toLocaleString()}
                                </td>
                                <td className="px-6 py-4 text-right">
                                    <div className="flex justify-end gap-2">
                                        <button
                                            onClick={() => onViewLogs(job.id)}
                                            className="text-indigo-600 hover:text-indigo-800 text-xs font-bold uppercase tracking-wider bg-indigo-50 hover:bg-indigo-100 px-3 py-1.5 rounded-lg transition-all"
                                        >
                                            Logs
                                        </button>
                                        {(job.status === 'COMPLETED' || job.status === 'FAILED') && job.created_records?.length > 0 && (
                                            <button
                                                onClick={() => onCleanup(job.id)}
                                                className="text-red-600 hover:text-red-800 text-xs font-bold uppercase tracking-wider bg-red-50 hover:bg-red-100 px-3 py-1.5 rounded-lg transition-all"
                                            >
                                                Cleanup
                                            </button>
                                        )}
                                    </div>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

export function LogViewerModal({ isOpen, onClose, logs, jobId }) {
    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
            <div className="bg-white rounded-3xl w-full max-w-2xl max-h-[80vh] flex flex-col shadow-2xl overflow-hidden animate-scale-up">
                <div className="px-8 py-6 border-b border-gray-100 flex justify-between items-center bg-gray-50">
                    <div>
                        <h3 className="text-xl font-bold text-gray-800">Job Logs #{jobId}</h3>
                        <p className="text-sm text-gray-500">Step-by-step execution details</p>
                    </div>
                    <button onClick={onClose} className="text-gray-400 hover:text-gray-600 p-2 rounded-full hover:bg-white transition-all">
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                    </button>
                </div>

                <div className="flex-1 overflow-y-auto p-8 bg-gray-900 font-mono text-sm leading-relaxed">
                    {!logs || logs.length === 0 ? (
                        <p className="text-gray-500 italic">No logs available yet...</p>
                    ) : (
                        <div className="space-y-3">
                            {logs.map((log, i) => (
                                <div key={i} className="flex gap-4 group">
                                    <span className="text-gray-600 shrink-0 select-none">[{new Date(log.time).toLocaleTimeString([], { hour12: false })}]</span>
                                    <span className={`font-bold shrink-0 w-12 ${log.level === 'ERROR' ? 'text-red-400' :
                                        log.level === 'WARN' ? 'text-yellow-400' : 'text-blue-400'
                                        }`}>{log.level}</span>
                                    <span className="text-gray-300 break-words">{log.message}</span>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                <div className="px-8 py-4 bg-gray-50 border-t border-gray-100 flex justify-end">
                    <button onClick={onClose} className="bg-gray-800 hover:bg-gray-900 text-white px-6 py-2 rounded-xl text-sm font-semibold transition-all shadow-lg shadow-gray-200">
                        Close
                    </button>
                </div>
            </div>
        </div>
    );
}
