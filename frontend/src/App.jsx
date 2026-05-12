import { useState, Suspense } from 'react';
import { 
  Upload, 
  Settings, 
  CheckCircle, 
  AlertCircle, 
  Loader2, 
  Download,
  Terminal,
  Cpu,
  Zap
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Canvas } from '@react-three/fiber';
import UploadZone from './components/UploadZone';
import Controls from './components/Controls';
import Loader from './components/Loader';
import Cursor from './components/Cursor';
import VoidGrid from './components/VoidGrid';
import { uploadVideo, getDownloadUrl } from './api';
import './App.css';

function App() {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('idle'); // idle, uploading, processing, completed, failed
  const [taskId, setTaskId] = useState(null);
  const [error, setError] = useState(null);
  const [isAppReady, setIsAppReady] = useState(false);
  
  const [settings, setSettings] = useState({
    flip: false,
    zoom: false,
    color: false,
    noise: false,
    audio_shift: false,
    depth: false
  });

  const handleProcess = async () => {
    if (!file) return;
    
    try {
      setStatus('uploading');
      setError(null);
      
      const { data } = await uploadVideo(file, settings);
      
      if (data.task_id) {
        setTaskId(data.task_id);
        setStatus('processing');
        
        // Mocking processing time for demo purposes
        setTimeout(() => {
          setStatus('completed');
        }, 5000);
      }
    } catch (err) {
      setError(err.message || 'Processing failed. Please try again.');
      setStatus('failed');
    }
  };

  const springTransition = {
    type: "spring",
    damping: 20,
    stiffness: 100,
    mass: 1.5
  };

  return (
    <div className="min-h-screen bg-[#050505] text-white selection:bg-blue-500/30 font-sans overflow-hidden">
      <Loader onComplete={() => setIsAppReady(true)} />
      <Cursor />
      
      {/* Background Grid - WebGPU Shader Version */}
      <div className="fixed inset-0 pointer-events-none">
        <Canvas camera={{ position: [0, 5, 10], fov: 45 }}>
          <Suspense fallback={null}>
            <VoidGrid />
          </Suspense>
        </Canvas>
        <div className="absolute inset-0 bg-gradient-to-t from-[#050505] via-transparent to-[#050505]"></div>
      </div>

      <AnimatePresence>
        {isAppReady && (
          <motion.div 
            initial={{ opacity: 0, y: 40, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={springTransition}
            className="relative z-10 max-w-4xl mx-auto py-12 px-4 md:py-24"
          >
            <header className="text-center space-y-6 mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-white/10 bg-white/5 backdrop-blur-md mb-4">
            <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></span>
            <span className="meta-text">System Status: Nominal</span>
          </div>
          <h1 className="text-5xl md:text-8xl font-bold tracking-tighter text-white uppercase italic leading-none">
            Aether <span className="text-blue-500">Engine</span>
          </h1>
          <p className="text-slate-400 text-lg max-w-xl mx-auto font-light">
            Cognitive video reconstruction & signature obfuscation.
          </p>
        </header>

        <main className="space-y-12">
          {status === 'idle' || status === 'failed' ? (
            <>
              <section className="glass-obsidian rounded-3xl p-8 md:p-12 space-y-12 relative overflow-hidden">
                <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-blue-500/50 to-transparent"></div>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
                  <div className="space-y-6">
                    <div className="flex items-center justify-between">
                      <h2 className="meta-text flex items-center gap-2">
                        <Upload className="w-3 h-3" /> 01. Source Acquisition
                      </h2>
                    </div>
                    <UploadZone onFileSelect={setFile} selectedFile={file} />
                  </div>

                  <div className="space-y-6">
                    <div className="flex items-center justify-between">
                      <h2 className="meta-text flex items-center gap-2">
                        <Settings className="w-3 h-3" /> 02. Parameters
                      </h2>
                    </div>
                    <Controls settings={settings} setSettings={setSettings} />
                  </div>
                </div>

                {error && (
                  <div className="bg-red-500/10 border border-red-500/50 text-red-500 p-4 rounded-xl flex items-center gap-3">
                    <AlertCircle className="w-5 h-5" />
                    <span className="text-sm font-mono">{error}</span>
                  </div>
                )}

                <button
                  disabled={!file}
                  onClick={handleProcess}
                  className="w-full py-6 bg-white text-black hover:bg-blue-500 hover:text-white disabled:opacity-20 disabled:cursor-not-allowed font-bold rounded-2xl transition-all text-sm uppercase tracking-widest flex items-center justify-center gap-3 group overflow-hidden relative"
                >
                  <span className="relative z-10 flex items-center gap-3">
                    <Zap className="w-4 h-4 fill-current group-hover:animate-bounce" />
                    Initiate Reconstruction
                  </span>
                  <div className="absolute inset-0 bg-gradient-to-r from-blue-600 to-blue-400 translate-y-full group-hover:translate-y-0 transition-transform duration-500"></div>
                </button>

                <div className="pt-8 border-t border-white/5 flex flex-wrap gap-6 justify-center opacity-40">
                  <div className="flex items-center gap-2">
                    <Cpu className="w-3 h-3" />
                    <span className="meta-text text-[8px]">Neural Lattice v2.1</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Terminal className="w-3 h-3" />
                    <span className="meta-text text-[8px]">SIG_OFS: 99.4%</span>
                  </div>
                </div>
              </section>
            </>
          ) : (
            <div className="glass-obsidian rounded-3xl p-12 md:p-24 text-center space-y-12 relative overflow-hidden">
              <div className="absolute inset-0 bg-blue-500/5 animate-pulse"></div>
              {status === 'uploading' || status === 'processing' ? (
                <div className="flex flex-col items-center gap-8 relative z-10">
                  <div className="relative">
                    <div className="absolute inset-0 blur-2xl bg-blue-500/40 animate-pulse"></div>
                    <Loader2 className="w-20 h-20 text-blue-500 animate-spin relative z-10" />
                  </div>
                  <div className="space-y-4">
                    <h2 className="text-2xl font-bold text-white uppercase tracking-tighter italic">
                      {status === 'uploading' ? 'Acquiring Stream...' : 'Reconstructing Lattice...'}
                    </h2>
                    <div className="flex flex-col items-center gap-2">
                      <div className="w-48 h-1 bg-white/10 rounded-full overflow-hidden">
                        <div className="h-full bg-blue-500 animate-[progress_2s_ease-in-out_infinite]"></div>
                      </div>
                      <p className="meta-text text-blue-500/60 animate-pulse">Processing Signatures</p>
                    </div>
                  </div>
                </div>
              ) : status === 'completed' ? (
                <div className="flex flex-col items-center gap-8 relative z-10">
                  <div className="bg-blue-500/20 p-6 rounded-full relative">
                    <div className="absolute inset-0 blur-xl bg-blue-500/20 animate-ping"></div>
                    <CheckCircle className="w-20 h-20 text-blue-500" />
                  </div>
                  <div className="space-y-4">
                    <h2 className="text-3xl font-bold text-white uppercase tracking-tighter italic">Process Complete</h2>
                    <p className="text-slate-400 font-light italic">
                      Lattice successfully reconstructed and signatures scrubbed.
                    </p>
                  </div>
                  <div className="flex flex-col sm:flex-row gap-4 w-full max-w-md">
                    <button
                      onClick={() => setStatus('idle')}
                      className="flex-1 px-8 py-4 bg-white/5 hover:bg-white/10 border border-white/10 text-white meta-text rounded-xl transition-all"
                    >
                      New Sequence
                    </button>
                    <a
                      href={getDownloadUrl(taskId)}
                      className="flex-1 px-8 py-4 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl transition-all flex items-center justify-center gap-2 shadow-xl shadow-blue-600/20 uppercase tracking-widest text-xs"
                    >
                      <Download className="w-4 h-4" />
                      Download
                    </a>
                  </div>
                </div>
              ) : null}
            </div>
          )}
        </main>
        
        <footer className="pt-24 text-center space-y-4 opacity-30">
          <div className="h-px w-24 bg-gradient-to-r from-transparent via-white to-transparent mx-auto"></div>
          <p className="meta-text text-[8px]">
            &copy; 2024 AETHER INDUSTRIES. UNIFIED VIDEO DEFENSE PROTOCOL.
          </p>
        </footer>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default App;
