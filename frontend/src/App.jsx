import React from 'react';
import NexusTerminal from './components/NexusTerminal';
import UploadZone from './components/UploadZone';
import { parseIngestion } from './lib/parser';
import useStore from './store/useStore';

function App() {
  const { addPart, setNexusStatus } = useStore();

  const handleFileSelect = async (file) => {
    if (!file) return;
    
    setNexusStatus('processing', `Ingesting ${file.name}...`);
    try {
      const parts = await parseIngestion(file);
      parts.forEach(part => addPart(part));
      setNexusStatus('complete', `Successfully ingested ${file.name}`);
    } catch (error) {
      setNexusStatus('error', `Failed to ingest: ${error.message}`);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 p-8 font-sans">
      <div className="max-w-5xl mx-auto space-y-12">
        <header className="flex justify-between items-center border-b border-slate-800 pb-8">
          <div>
            <h1 className="text-4xl font-extrabold tracking-tighter text-white">AETHER</h1>
            <p className="text-slate-400">Parametric CAD Ingestion & Control</p>
          </div>
          <div className="text-right">
            <div className="text-xs uppercase tracking-widest text-slate-500 mb-1">Sentinel Status</div>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></div>
              <span className="text-sm font-mono text-blue-400">ACTIVE</span>
            </div>
          </div>
        </header>

        <main className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <section className="md:col-span-2 space-y-8">
            <div className="bg-slate-900 rounded-2xl p-6 border border-slate-800">
              <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
                <span className="w-1.5 h-6 bg-blue-500 rounded-full"></span>
                VLM Ingestion Pipeline
              </h2>
              <UploadZone onFileSelect={handleFileSelect} />
            </div>

            <NexusTerminal />
          </section>

          <aside className="space-y-8">
            <div className="bg-slate-900 rounded-2xl p-6 border border-slate-800 h-full">
              <h2 className="text-xl font-bold mb-4">Metadata & Confidence</h2>
              <p className="text-sm text-slate-400 mb-4">
                Real-time confidence scores and lead times for identified components.
              </p>
              {/* This will be more populated as parts are added */}
              <div className="space-y-4">
                <div className="p-4 bg-slate-950 rounded-lg border border-slate-800">
                  <div className="text-xs text-slate-500 uppercase">System Load</div>
                  <div className="text-xl font-mono">0.02ms</div>
                </div>
              </div>
            </div>
          </aside>
        </main>
      </div>
    </div>
  );
}

export default App;
