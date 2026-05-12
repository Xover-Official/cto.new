import React, { useState } from 'react';
import useStore from '../store/useStore';
import { handleNexusCommand } from '../lib/nexus';

const NexusTerminal = () => {
  const [command, setCommand] = useState('');
  const { nexusStatus, nexusMessage, bom } = useStore();

  const onSubmit = (e) => {
    e.preventDefault();
    if (command.trim()) {
      handleNexusCommand(command);
      setCommand('');
    }
  };

  return (
    <div className="p-4 bg-slate-900 text-white rounded-lg border border-slate-700">
      <h2 className="text-xl font-bold mb-4">Nexus Command Center</h2>
      
      <div className="mb-4">
        <p className="text-sm text-slate-400">Status: 
          <span className={`ml-2 ${nexusStatus === 'complete' ? 'text-green-400' : 'text-blue-400'}`}>
            {nexusStatus.toUpperCase()}
          </span>
        </p>
        <p className="text-sm italic">{nexusMessage}</p>
      </div>

      <form onSubmit={onSubmit} className="flex gap-2 mb-6">
        <input
          type="text"
          value={command}
          onChange={(e) => setCommand(e.target.value)}
          placeholder="Enter command (e.g., 'Create M5 Bolt')"
          className="flex-1 bg-slate-800 border border-slate-700 rounded px-3 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button 
          type="submit"
          className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded font-medium transition-colors"
        >
          Execute
        </button>
      </form>

      <div>
        <h3 className="text-lg font-semibold mb-2">BOM Tracking</h3>
        <ul className="space-y-2">
          {bom.map((part) => (
            <li key={part.id} className="bg-slate-800 p-3 rounded border border-slate-700">
              <div className="flex justify-between">
                <span className="font-bold">{part.name}</span>
                <span className="text-xs text-slate-400">ID: {part.id.slice(0, 8)}</span>
              </div>
              <div className="text-sm text-slate-300 mt-1">
                Params: {JSON.stringify(part.params)}
              </div>
              <div className="flex justify-between mt-2 text-xs">
                <span className="text-blue-300">Confidence: {(part.confidence * 100).toFixed(1)}%</span>
                <span className="text-orange-300">Lead Time: {part.leadTime}</span>
              </div>
            </li>
          ))}
          {bom.length === 0 && <p className="text-slate-500 italic">No parts in BOM</p>}
        </ul>
      </div>
    </div>
  );
};

export default NexusTerminal;
