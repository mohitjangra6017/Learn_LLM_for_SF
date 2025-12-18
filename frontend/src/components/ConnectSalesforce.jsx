import React from 'react';

export function ConnectSalesforce({ onConnect, isConnecting, error }) {
    return (
        <div className="flex flex-col space-y-4 items-center w-full">
            <button
                onClick={onConnect}
                disabled={isConnecting}
                className={`bg-[#00A1E0] hover:bg-[#0081B3] text-white px-8 py-3 rounded-lg font-semibold shadow-md transition-all transform hover:scale-105 flex items-center gap-2 ${isConnecting ? 'opacity-75 cursor-wait' : ''}`}
            >
                <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                {isConnecting ? 'Connecting...' : 'Connect Salesforce Org'}
            </button>

            {error && (
                <div className="text-red-600 text-sm bg-red-50 px-4 py-2 rounded-md border border-red-200">
                    {error}
                </div>
            )}
        </div>
    );
}
