import React, { useState, useEffect } from 'react';
import { Shield, CheckCircle, Loader2, Download, AlertCircle } from 'lucide-react';
import UploadZone from './components/UploadZone';
import Controls from './components/Controls';
import { uploadVideo, getStatus, getDownloadUrl } from './api';

function App() {
  const [file, setFile] = useState(null);
  const [settings, setSettings] = useState({
    flip: true,
    zoom: true,
    color: true,
    noise: false,
    audio_shift: false,
  });
  const [taskId, setTaskId] = useState(null);
  const [status, setStatus] = useState('idle'); // idle, uploading, processing, completed, failed
  const [error, setError] = useState(null);

  useEffect(() => {
    let interval;
    if (status === 'processing' && taskId) {
      interval = setInterval(async () => {
        try {
          const { data } = await getStatus(taskId);
          if (data.status === 'completed') {
            setStatus('completed');
            clearInterval(interval);
          } else if (data.status === 'failed') {
            setStatus('failed');
            setError('Video processing failed');
            clearInterval(interval);
          }
        } catch (err) {
          console.error('Status poll error:', err);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [status, taskId]);

  const handleProcess = async () => {
    if (!file) return;
    
    setStatus('uploading');
    setError(null);
    
    try {
      const { data } = await uploadVideo(file, settings);
      setTaskId(data.task_id);
      setStatus('processing');
    } catch (err) {
      setStatus('failed');
      setError('Upload failed. Please check your connection.');
      console.error(err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-12">
      <div className="max-w-4xl mx-auto space-y-12">
        {/* Header */}
        <header className="text-center space-y-4">
          <div className="inline-flex items-center justify-center p-3 bg-blue-500/10 rounded-2xl mb-4">
            <Shield className="w-10 h-10 text-blue-500" />
          </div>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-white">
            Video Uniqueness Engine
          </h1>
          <p className="text-slate-400 text-lg max-w-2xl mx-auto">
            Transform your videos to bypass duplicate detection systems using AI-driven visual and audio signature modifications.
          </p>
        </header>

        <main className="space-y-8">
          {status === 'idle' || status === 'failed' ? (
            <>
              <section className="bg-slate-900/50 border border-slate-800 rounded-2xl p-6 md:p-8 space-y-8">
                <div className="space-y-4">
                  <h2 className="text-xl font-semibold flex items-center gap-2 text-white">
                    1. Upload Source Video
                  </h2>
                  <UploadZone onFileSelect={setFile} selectedFile={file} />
                </div>

                <div className="space-y-4">
                  <h2 className="text-xl font-semibold flex items-center gap-2 text-white">
                    2. Transformation Settings
                  </h2>
                  <Controls settings={settings} setSettings={setSettings} />
                </div>

                {error && (
                  <div className="bg-red-500/10 border border-red-500/50 text-red-500 p-4 rounded-lg flex items-center gap-3">
                    <AlertCircle className="w-5 h-5" />
                    <span>{error}</span>
                  </div>
                )}

                <button
                  disabled={!file}
                  onClick={handleProcess}
                  className="w-full py-4 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-bold rounded-xl transition-all text-lg shadow-lg shadow-blue-600/20"
                >
                  Generate Unique Video
                </button>
              </section>
            </>
          ) : (
            <div className="bg-slate-900/50 border border-slate-800 rounded-3xl p-12 text-center space-y-8">
              {status === 'uploading' || status === 'processing' ? (
                <div className="flex flex-col items-center gap-6">
                  <Loader2 className="w-16 h-16 text-blue-500 animate-spin" />
                  <div className="space-y-2">
                    <h2 className="text-2xl font-bold text-white">
                      {status === 'uploading' ? 'Uploading Video...' : 'Processing Signatures...'}
                    </h2>
                    <p className="text-slate-400">
                      This usually takes 10-30 seconds depending on video length.
                    </p>
                  </div>
                </div>
              ) : status === 'completed' ? (
                <div className="flex flex-col items-center gap-6">
                  <div className="bg-green-500/20 p-4 rounded-full">
                    <CheckCircle className="w-16 h-16 text-green-500" />
                  </div>
                  <div className="space-y-2">
                    <h2 className="text-2xl font-bold text-white">Uniqueness Complete!</h2>
                    <p className="text-slate-400">
                      Your video has been transformed and is ready for use.
                    </p>
                  </div>
                  <div className="flex gap-4">
                    <button 
                      onClick={() => setStatus('idle')}
                      className="px-8 py-3 bg-slate-800 hover:bg-slate-700 text-white font-medium rounded-xl transition-all"
                    >
                      Process Another
                    </button>
                    <a
                      href={getDownloadUrl(taskId)}
                      className="px-8 py-3 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl transition-all flex items-center gap-2 shadow-lg shadow-blue-600/20"
                    >
                      <Download className="w-5 h-5" />
                      Download Result
                    </a>
                  </div>
                </div>
              ) : null}
            </div>
          )}
        </main>

        <footer className="pt-12 border-t border-slate-800 text-center text-slate-500 text-sm">
          <p>© 2024 Video Uniqueness Engine. For educational purposes only.</p>
        </footer>
      </div>
    </div>
  );
}

export default App;
