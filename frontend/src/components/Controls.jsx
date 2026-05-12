import React from 'react';
import { 
  FlipHorizontal, 
  ZoomIn, 
  Palette, 
  Waves, 
  Volume2,
  Box,
  Eye,
  Activity,
  Layers
} from 'lucide-react';

const ControlToggle = ({ id, label, icon: Icon, active, onChange }) => (
  <button
    onClick={() => onChange(!active)}
    className={`group relative flex items-center gap-4 p-5 rounded-2xl border transition-all duration-300 ${
      active
        ? 'bg-blue-600/20 border-blue-500/50 text-white shadow-[0_0_20px_rgba(59,130,246,0.15)]'
        : 'bg-white/5 border-white/5 text-white/40 hover:border-white/20 hover:bg-white/[0.08]'
    }`}
  >
    <div className={`p-2 rounded-lg transition-colors ${active ? 'bg-blue-500 text-white' : 'bg-white/5 group-hover:bg-white/10'}`}>
      <Icon className="w-4 h-4" />
    </div>
    <div className="flex flex-col items-start gap-1">
      <span className="text-[10px] font-mono uppercase tracking-widest opacity-50">MOD_{id.toUpperCase()}</span>
      <span className="text-sm font-medium tracking-tight">{label}</span>
    </div>
    {active && (
      <div className="absolute top-3 right-3 w-1 h-1 rounded-full bg-blue-400 animate-pulse"></div>
    )}
  </button>
);

const Controls = ({ settings, setSettings }) => {
  const toggles = [
    { id: 'flip', label: 'Lattice Flip', icon: FlipHorizontal },
    { id: 'zoom', label: 'Recursive Zoom', icon: ZoomIn },
    { id: 'color', label: 'Spectral Shift', icon: Palette },
    { id: 'noise', label: 'Signal Entropy', icon: Waves },
    { id: 'audio_shift', label: 'Phase Shift', icon: Volume2 },
    { id: 'depth', label: 'Z-Depth Mod', icon: Layers },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      {toggles.map((t) => (
        <ControlToggle
          key={t.id}
          id={t.id}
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
