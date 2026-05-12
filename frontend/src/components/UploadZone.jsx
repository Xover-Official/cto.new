import React, { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, Video, FileCode } from 'lucide-react';

const UploadZone = ({ onFileSelect, selectedFile }) => {
  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      onFileSelect(acceptedFiles[0]);
    }
  }, [onFileSelect]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.mov', '.avi', '.mkv']
    },
    multiple: false
  });

  return (
    <div
      {...getRootProps()}
      className={`relative group border border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all duration-500 overflow-hidden ${
        isDragActive 
          ? 'border-blue-500 bg-blue-500/10' 
          : 'border-white/10 hover:border-white/30 bg-white/[0.02]'
      }`}
    >
      <input {...getInputProps()} />
      
      {/* Background decoration */}
      <div className="absolute top-0 left-0 p-2 opacity-20">
        <FileCode className="w-4 h-4" />
      </div>
      
      <div className="flex flex-col items-center gap-6 relative z-10">
        {selectedFile ? (
          <>
            <div className="relative">
              <div className="absolute inset-0 blur-xl bg-blue-500/20"></div>
              <Video className="w-16 h-16 text-blue-500 relative z-10" />
            </div>
            <div className="space-y-2">
              <p className="text-sm font-medium text-white tracking-tight">{selectedFile.name}</p>
              <p className="meta-text text-[10px]">{(selectedFile.size / (1024 * 1024)).toFixed(2)} MB // READY</p>
            </div>
          </>
        ) : (
          <>
            <div className="p-5 rounded-full bg-white/5 group-hover:bg-blue-500 group-hover:text-white transition-all duration-500">
              <Upload className="w-8 h-8 text-white/40 group-hover:text-white" />
            </div>
            <div className="space-y-2">
              <p className="text-sm font-medium text-white tracking-tight group-hover:text-blue-400 transition-colors">DROP SOURCE MATERIAL</p>
              <p className="meta-text text-[10px]">MAX PAYLOAD: 500MB</p>
            </div>
          </>
        )}
      </div>

      {/* Decorative corners */}
      <div className="absolute top-0 left-0 w-4 h-4 border-t border-l border-white/20 group-hover:border-blue-500/50 transition-colors"></div>
      <div className="absolute top-0 right-0 w-4 h-4 border-t border-r border-white/20 group-hover:border-blue-500/50 transition-colors"></div>
      <div className="absolute bottom-0 left-0 w-4 h-4 border-b border-l border-white/20 group-hover:border-blue-500/50 transition-colors"></div>
      <div className="absolute bottom-0 right-0 w-4 h-4 border-b border-r border-white/20 group-hover:border-blue-500/50 transition-colors"></div>
    </div>
  );
};

export default UploadZone;
