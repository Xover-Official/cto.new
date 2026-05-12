import React, { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, Video } from 'lucide-react';

const UploadZone = ({ onFileSelect, selectedFile }) => {
  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      onFileSelect(acceptedFiles[0]);
    }
  }, [onFileSelect]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.mov', '.avi', '.mkv'],
      'image/*': ['.jpg', '.jpeg', '.png'],
      'application/pdf': ['.pdf']
    },
    multiple: false
  });

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors ${
        isDragActive ? 'border-blue-500 bg-blue-500/10' : 'border-slate-700 hover:border-slate-500 bg-slate-800/50'
      }`}
    >
      <input {...getInputProps()} />
      <div className="flex flex-col items-center gap-4">
        {selectedFile ? (
          <>
            <Video className="w-12 h-12 text-blue-400" />
            <div>
              <p className="text-lg font-medium">{selectedFile.name}</p>
              <p className="text-sm text-slate-400">{(selectedFile.size / (1024 * 1024)).toFixed(2)} MB</p>
            </div>
          </>
        ) : (
          <>
            <Upload className="w-12 h-12 text-slate-400" />
            <div>
              <p className="text-lg font-medium">Click or drag file to upload</p>
              <p className="text-sm text-slate-400">MP4, JPG, PNG, PDF</p>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default UploadZone;
