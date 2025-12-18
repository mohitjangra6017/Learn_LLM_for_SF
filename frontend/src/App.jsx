import React, { useState, useEffect } from 'react';
import { ConnectSalesforce } from './components/ConnectSalesforce';
import { MetadataViewer } from './components/MetadataViewer';
import { ScenarioInput } from './components/ScenarioInput';
import { BlueprintViewer } from './components/BlueprintViewer';
import { ExecutionHistory, LogViewerModal } from './components/ExecutionDashboard';

function App() {
  const [backendStatus, setBackendStatus] = useState('Checking Backend...');
  const [isBackendUp, setIsBackendUp] = useState(false);
  const [sfConnected, setSfConnected] = useState(false);
  const [metadata, setMetadata] = useState(null);
  const [sobjects, setSobjects] = useState([]);
  const [selectedObj, setSelectedObj] = useState("Account");
  const [activeTab, setActiveTab] = useState('generate');

  // AI/Execution States
  const [blueprint, setBlueprint] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);

  // History States
  const [jobs, setJobs] = useState([]);
  const [instanceUrl, setInstanceUrl] = useState(null);
  const [currentPrompt, setCurrentPrompt] = useState("");
  const [selectedLogs, setSelectedLogs] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [isLogsModalOpen, setIsLogsModalOpen] = useState(false);

  const [loadingMeta, setLoadingMeta] = useState(false);
  const [connectError, setConnectError] = useState(null);
  const [isConnecting, setIsConnecting] = useState(false);

  const fetchJobs = async () => {
    try {
      const res = await fetch('http://localhost:8000/execution/jobs');
      if (res.ok) {
        const data = await res.json();
        setJobs(data.jobs || data); // Handle both old and new format
        setInstanceUrl(data.instance_url || null);
      }
    } catch (e) {
      console.error("Failed to fetch jobs", e);
    }
  };

  useEffect(() => {
    // Check Backend Health
    fetch('http://localhost:8000/health')
      .then(res => res.json())
      .then(data => {
        setBackendStatus(`Recall Backend: ${data.status}`);
        setIsBackendUp(true);
      })
      .catch(err => {
        setBackendStatus('Backend Disconnected');
        setIsBackendUp(false);
      });

    // Restore Session
    const savedConn = localStorage.getItem('sf_connected');
    if (savedConn === 'true') {
      setSfConnected(true);
      fetchObjects();
      fetchMetadata();
    }

    fetchJobs();
    // Poll jobs every 10 seconds if in history tab or if something is executing
    const interval = setInterval(() => {
      if (activeTab === 'history' || isExecuting) {
        fetchJobs();
      }
    }, 3000);
    return () => clearInterval(interval);
  }, [activeTab, isExecuting]);

  const fetchMetadata = async (objOverride) => {
    const targetObj = objOverride || selectedObj;
    setLoadingMeta(true);
    try {
      // Fetch metadata with validation rules and picklist dependencies
      const res = await fetch(`http://localhost:8000/metadata/${targetObj}?include_validation_rules=true&include_picklist_dependencies=true`, {
        headers: {} // Silently handled by backend JWT
      });
      if (!res.ok) throw new Error("Metadata fetch failed");
      const data = await res.json();
      setMetadata(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingMeta(false);
    }
  };

  const fetchObjects = async () => {
    try {
      const res = await fetch('http://localhost:8000/metadata/objects/list');
      if (res.ok) {
        const data = await res.json();
        setSobjects(data);
      }
    } catch (e) {
      console.error("Failed to fetch objects", e);
    }
  };

  const handleConnect = async () => {
    setIsConnecting(true);
    setConnectError(null);

    try {
      const res = await fetch('http://localhost:8000/auth/jwt-login', { method: 'POST' });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Connection failed");
      }

      const data = await res.json();

      if (data.access_token) {
        setSfConnected(true);
        localStorage.setItem('sf_connected', 'true'); // PERSIST
        fetchObjects();
        fetchMetadata();
      }
    } catch (e) {
      console.error("Failed to connect", e);
      setConnectError(e.message);
      setSfConnected(false);
    } finally {
      setIsConnecting(false);
    }
  };

  const handleGenerate = async (prompt) => {
    setGenerating(true);
    setBlueprint(null);
    setCurrentPrompt(prompt);
    try {
      const payload = {
        prompt: prompt,
        metadata: metadata || {}
      };

      const res = await fetch('http://localhost:8000/blueprint/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(errorData.detail || `Server error: ${res.status}`);
      }

      const result = await res.json();
      setBlueprint(result);
      
      // Dynamically update primary object based on blueprint
      if (result.execution_order && result.execution_order.length > 0) {
        const primaryObj = result.execution_order[0];
        // Only update if it's different and exists in our objects list
        if (primaryObj !== selectedObj && sobjects.some(obj => obj.name === primaryObj)) {
          setSelectedObj(primaryObj);
          fetchMetadata(primaryObj);
        }
      }

    } catch (e) {
      console.error("Blueprint generation error:", e);
      let errorMessage = e.message;
      
      // User-friendly error messages
      if (errorMessage.includes("Both AI providers") || (errorMessage.includes("quota") && errorMessage.includes("OpenAI"))) {
        errorMessage = "⚠️ Both AI services (Gemini and OpenAI) have exceeded their quotas.\n\n" +
                       "Please:\n" +
                       "• Wait a few hours for quota limits to reset\n" +
                       "• Check your API billing/usage limits\n" +
                       "• Try again later";
      } else if (errorMessage.includes("quota") || errorMessage.includes("429") || errorMessage.includes("rate limit") || errorMessage.includes("insufficient_quota")) {
        errorMessage = "AI service quota exceeded. The system will automatically retry with a fallback service if available. Please wait a moment and try again.";
      } else if (errorMessage.includes("AI Intelligence Unavailable")) {
        errorMessage = "AI service not configured. Please set OPENAI_API_KEY or GEMINI_API_KEY in the backend environment.";
      } else if (errorMessage.includes("Failed to parse")) {
        errorMessage = "AI returned invalid response. Please try again with a different prompt.";
      }
      
      alert(`Failed to generate blueprint:\n\n${errorMessage}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleExecute = async (blueprintData) => {
    // Removed blocking confirm for smoother automated verification
    setIsExecuting(true);
    try {
      const res = await fetch('http://localhost:8000/execution/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          blueprint: blueprintData,
          prompt: currentPrompt
        })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Execution failed");
      }

      const result = await res.json();
      alert(`Success! Job Started (ID: ${result.job_id}). Records are being created in background.`);
      fetchJobs();
      setActiveTab('history');

    } catch (e) {
      alert("Execution Error: " + e.message);
    } finally {
      setIsExecuting(false);
    }
  };

  const handeViewLogs = async (jobId) => {
    setSelectedJobId(jobId);
    setIsLogsModalOpen(true);
    try {
      const res = await fetch(`http://localhost:8000/execution/${jobId}/logs`);
      if (res.ok) {
        const data = await res.json();
        setSelectedLogs(data);
      }
    } catch (e) {
      console.error("Failed to fetch logs", e);
    }
  };

  const handleCleanup = async (jobId) => {
    if (!window.confirm("Are you sure you want to delete all records created by this job?")) return;

    try {
      const res = await fetch(`http://localhost:8000/execution/jobs/${jobId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        alert("Cleanup requested. Records will be deleted in the background.");
        fetchJobs();
      } else {
        const err = await res.json();
        alert("Cleanup failed: " + (err.detail || "Unknown error"));
      }
    } catch (e) {
      console.error("Cleanup error", e);
    }
  };

  return (
    <div className="h-screen overflow-hidden bg-gradient-to-br from-gray-50 via-indigo-50/30 to-purple-50/30 font-sans flex flex-col">
      {/* Header */}
      <div className="bg-white/80 backdrop-blur-sm border-b border-gray-200 sticky top-0 z-40 shadow-sm">
        <div className="max-w-[1920px] mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-black text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-500 tracking-tight">
                AI Data Builder
              </h1>
              <p className="text-sm text-gray-500 font-medium mt-1">
                Generate and deploy real Salesforce test data with AI intelligence
              </p>
            </div>
            <div className="flex items-center gap-4">
              <div className={`px-4 py-1.5 rounded-full text-[10px] font-black uppercase tracking-widest ${isBackendUp ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                ● {backendStatus}
              </div>
              <div className="flex bg-gray-100 p-1 rounded-xl">
                <button
                  onClick={() => setActiveTab('generate')}
                  className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${activeTab === 'generate' ? 'bg-white text-indigo-600 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}
                >
                  Generate
                </button>
                <button
                  onClick={() => setActiveTab('history')}
                  className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${activeTab === 'history' ? 'bg-white text-indigo-600 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}
                >
                  Execution History
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content - Full Width */}
      <div className="max-w-[1920px] mx-auto px-6 py-6 flex-1 min-h-0 overflow-hidden">
        <div className="bg-white rounded-2xl shadow-xl border border-gray-100 flex flex-col h-full">

          <div className="flex-1 p-6 min-h-0 overflow-hidden">
            {!sfConnected ? (
              <div className="h-full flex flex-col items-center justify-center">
                <ConnectSalesforce
                  onConnect={handleConnect}
                  isConnecting={isConnecting}
                  error={connectError}
                />
              </div>
            ) : (
              <div className="animate-fade-in-up w-full h-full overflow-hidden">
                {activeTab === 'generate' ? (
                  <div className="grid grid-cols-12 gap-6 h-full min-h-0">
                    {/* Left Side - Input & Metadata (40%) */}
                    <div className="col-span-12 lg:col-span-5 flex flex-col gap-6 min-h-0 overflow-hidden">
                      {/* Primary Object Selector - Always reserve space */}
                      <div className="flex flex-col gap-3 bg-gradient-to-r from-indigo-50 to-purple-50 p-4 rounded-xl border border-indigo-100 shadow-sm shrink-0 relative z-10">
                        <div className="flex items-center gap-4">
                          <label className="text-gray-700 font-bold text-sm uppercase tracking-wider whitespace-nowrap shrink-0">Primary Object</label>
                          {sobjects.length > 0 ? (
                            <select
                              value={selectedObj}
                              onChange={(e) => {
                                setSelectedObj(e.target.value);
                                fetchMetadata(e.target.value);
                              }}
                              className="flex-1 p-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-indigo-500 bg-white font-medium text-black min-w-0 max-w-full"
                              style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}
                            >
                              {sobjects.map(obj => (
                                <option key={obj.name} value={obj.name}>{obj.label} ({obj.name})</option>
                              ))}
                            </select>
                          ) : (
                            <div className="flex-1 p-2 border border-gray-200 rounded-lg bg-gray-100 text-gray-400 text-sm min-w-0">
                              Loading objects...
                            </div>
                          )}
                        </div>
                        
                        {/* Show related objects from blueprint */}
                        {blueprint && blueprint.execution_order && blueprint.execution_order.length > 0 && (
                          <div className="flex items-center gap-2 pt-2 border-t border-indigo-200">
                            <span className="text-[10px] font-bold text-gray-500 uppercase tracking-wider shrink-0">
                              {blueprint.execution_order.length > 1 ? 'Object Flow:' : 'Target Object:'}
                            </span>
                            <div className="flex items-center gap-2 flex-wrap">
                              {blueprint.execution_order.map((objType, idx) => {
                                const isPrimary = objType === selectedObj;
                                const isFirst = idx === 0;
                                const objDef = blueprint.objects.find(o => o.type === objType);
                                // Determine if this is a parent/root object (first in execution order or matches selected)
                                const isRootParent = isFirst || isPrimary;
                                return (
                                  <div key={idx} className="flex items-center gap-1.5">
                                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-tighter ${
                                      isPrimary 
                                        ? 'bg-indigo-600 text-white shadow-sm' 
                                        : isRootParent && !isPrimary
                                        ? 'bg-green-100 text-green-700 border border-green-300'
                                        : 'bg-white border border-indigo-300 text-indigo-700'
                                    }`}>
                                      {isPrimary && '★ '}
                                      {isRootParent && !isPrimary && '🔗 '}
                                      {objType}
                                      {objDef && ` (${objDef.count})`}
                                    </span>
                                    {idx < blueprint.execution_order.length - 1 && (
                                      <svg className="w-3 h-3 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7"></path>
                                      </svg>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                        )}
                      </div>

                      <div className="flex flex-col gap-6 flex-1 min-h-0 overflow-hidden">
                        <div className="shrink-0">
                          <ScenarioInput
                            onGenerate={handleGenerate}
                            loading={generating}
                            hasTemplate={!!metadata}
                          />
                        </div>
                        <div className="flex-1 min-h-0 overflow-hidden">
                          <MetadataViewer metadata={metadata} loading={loadingMeta} />
                        </div>
                      </div>
                    </div>

                    {/* Right Side - Blueprint & Execution (60%) */}
                    <div className="col-span-12 lg:col-span-7 flex flex-col gap-6 min-h-0 overflow-hidden">
                      <BlueprintViewer
                        blueprint={blueprint}
                        onExecute={handleExecute}
                        isExecuting={isExecuting}
                      />
                    </div>
                  </div>
                ) : (
                  <div className="h-full overflow-hidden">
                    <ExecutionHistory
                      jobs={jobs}
                      instanceUrl={instanceUrl}
                      onViewLogs={handeViewLogs}
                      onCleanup={handleCleanup}
                    />
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      <LogViewerModal
        isOpen={isLogsModalOpen}
        onClose={() => setIsLogsModalOpen(false)}
        logs={selectedLogs}
        jobId={selectedJobId}
      />
    </div>
  );
}

export default App;
