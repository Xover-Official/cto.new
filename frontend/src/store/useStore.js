import { create } from 'zustand';

const useStore = create((set) => ({
  // Bill of Materials (BOM)
  bom: [],
  
  // Sentinel Orb Status
  nexusStatus: 'idle', // idle, processing, complete, error
  nexusMessage: '',

  // Actions
  setBom: (bom) => set({ bom }),
  
  addPart: (part) => set((state) => ({ 
    bom: [...state.bom, {
      id: crypto.randomUUID(),
      name: part.name || 'Unknown Part',
      params: part.params || {},
      confidence: part.confidence || 0,
      leadTime: part.leadTime || 'Unknown',
      status: part.status || 'pending'
    }] 
  })),

  updatePart: (id, updates) => set((state) => ({
    bom: state.bom.map((part) => part.id === id ? { ...part, ...updates } : part)
  })),

  removePart: (id) => set((state) => ({
    bom: state.bom.filter((part) => part.id !== id)
  })),

  setNexusStatus: (status, message = '') => set({ 
    nexusStatus: status, 
    nexusMessage: message 
  }),
}));

export default useStore;
