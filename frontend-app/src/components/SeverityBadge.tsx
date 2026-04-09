import { Tag } from 'antd'

const SEVERITY_COLORS: Record<string, string> = {
  critical: 'red',
  high: 'orange',
  medium: 'gold',
  low: 'blue',
  informational: 'default',
}

export function SeverityBadge({ severity }: { severity: string }) {
  const color = SEVERITY_COLORS[severity?.toLowerCase()] || 'default'
  return <Tag color={color}>{severity?.toUpperCase() || 'UNKNOWN'}</Tag>
}
