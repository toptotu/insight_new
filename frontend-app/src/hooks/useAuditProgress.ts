import { useEffect, useRef } from 'react'
import { WS_BASE } from '../services/api'
import { useAuditStore } from '../stores/auditStore'

export function useAuditProgress(auditId: string | null) {
  const setProgress = useAuditStore((s) => s.setProgress)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!auditId) return

    const connect = () => {
      const ws = new WebSocket(`${WS_BASE}/audit/ws/${auditId}/progress`)
      wsRef.current = ws

      ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data)
          setProgress(auditId, data)
        } catch {}
      }

      ws.onerror = () => {
        setTimeout(connect, 3000)
      }
    }

    connect()
    return () => {
      wsRef.current?.close()
    }
  }, [auditId])
}
