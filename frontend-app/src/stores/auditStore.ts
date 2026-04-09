import { create } from 'zustand'

export interface ProgressEvent {
  audit_id: string
  stage: string
  progress: number
  message?: string
  elapsed_seconds: number
  timestamp: string
}

interface AuditState {
  tasks: any[]
  currentAuditId: string | null
  progress: Record<string, ProgressEvent>
  reports: Record<string, any>
  setTasks: (tasks: any[]) => void
  setCurrentAuditId: (id: string | null) => void
  setProgress: (auditId: string, event: ProgressEvent) => void
  setReport: (auditId: string, report: any) => void
}

export const useAuditStore = create<AuditState>((set) => ({
  tasks: [],
  currentAuditId: null,
  progress: {},
  reports: {},
  setTasks: (tasks) => set({ tasks }),
  setCurrentAuditId: (id) => set({ currentAuditId: id }),
  setProgress: (auditId, event) =>
    set((state) => ({ progress: { ...state.progress, [auditId]: event } })),
  setReport: (auditId, report) =>
    set((state) => ({ reports: { ...state.reports, [auditId]: report } })),
}))
