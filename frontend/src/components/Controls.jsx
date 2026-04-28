import React from 'react';
import { FlipHorizontal, ZoomIn, Palette, Waves, Volume2 } from 'lucide-react';

const ControlToggle = ({ label, icon: Icon, active, onChange }) => (
  <button
    onClick={() => onChange(!active)}
    className={`flex items-center gap-3 p-4 rounded-lg border transition-all ${
      active 
        ? 'bg-blue-600 border-blue-400 text-white shadow-lg shadow-blue-900/20' 
        : 'bg-slate-800 border-slate-700 text-slate-400 hover:border-slate-500'
    }`}
  >
    <Icon className="w-5 h-5" />
    <span className="font-medium">{label}</span>
  </button>
);

const Controls = ({ settings, setSettings }) => {
  const toggles = [
    { id: 'flip', label: 'Horizontal Flip', icon: FlipHorizontal },
    { id: 'zoom', label: 'Subtle Zoom', icon: ZoomIn },
    { id: 'color', label: 'Color Jitter', icon: Palette },
    { id: 'noise', label: 'Noise Injection', icon: Waves },
    { id: 'audio_shift', label: 'Audio Shift', icon: Volume2 },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {toggles.map((t) => (
        <ControlToggle
          key={t.id}
          label={t.label}
          icon={t.icon}
          active={settings[t.id]}
          onChange={(val) => setSettings({ ...settings, [t.id]: val })}
        />
      ))}
    </div>
  );
};

export default Controls;
