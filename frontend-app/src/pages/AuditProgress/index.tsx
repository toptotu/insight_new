import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Progress, Steps, Typography, Space, Button, Spin, Alert, Statistic, Row, Col
} from 'antd'
import {
  CheckCircleOutlined, LoadingOutlined, ClockCircleOutlined, FileSearchOutlined
} from '@ant-design/icons'
import { useAuditStore } from '../../stores/auditStore'
import { useAuditProgress } from '../../hooks/useAuditProgress'
import { auditApi } from '../../services/api'

const { Title, Text } = Typography

const STAGES = [
  { key: 'planning', title: 'Planning', desc: 'Analyzing target code' },
  { key: 'scanning', title: 'Scanning', desc: 'Running multi-scanner engine' },
  { key: 'deduplication', title: 'Deduplication', desc: 'Merging duplicate findings' },
  { key: 'validation', title: 'Validation', desc: 'Multi-stage verification' },
  { key: 'enhancing', title: 'Enhancing', desc: 'Generating fix recommendations' },
  { key: 'completed', title: 'Complete', desc: 'Audit finished' },
]

const STAGE_INDEX: Record<string, number> = Object.fromEntries(
  STAGES.map((s, i) => [s.key, i])
)

export default function AuditProgressPage() {
  const { auditId } = useParams<{ auditId: string }>()
  const navigate = useNavigate()
  const progress = useAuditStore((s) => auditId ? s.progress[auditId] : undefined)
  const [taskStatus, setTaskStatus] = useState<any>(null)

  useAuditProgress(auditId || null)

  useEffect(() => {
    if (!auditId) return
    const poll = async () => {
      try {
        const res = await auditApi.getStatus(auditId)
        setTaskStatus(res.data)
        if (res.data.status === 'completed') {
          navigate(`/report/${auditId}`)
        }
      } catch {}
    }
    poll()
    const interval = setInterval(poll, 3000)
    return () => clearInterval(interval)
  }, [auditId])

  const currentStage = progress?.stage || taskStatus?.status || 'planning'
  const currentStageIndex = STAGE_INDEX[currentStage] ?? 0
  const progressPct = Math.round((progress?.progress || 0) * 100)

  if (taskStatus?.status === 'failed') {
    return (
      <div style={{ maxWidth: 700, margin: '40px auto' }}>
        <Alert
          type="error"
          message="Audit Failed"
          description={taskStatus.error || 'An unexpected error occurred'}
          action={<Button onClick={() => navigate('/')}>New Audit</Button>}
        />
      </div>
    )
  }

  return (
    <div style={{ maxWidth: 700, margin: '40px auto', padding: '0 16px' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <Card>
          <Space direction="vertical" size={16} style={{ width: '100%' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              {currentStage === 'completed' ? (
                <CheckCircleOutlined style={{ fontSize: 24, color: '#52c41a' }} />
              ) : (
                <LoadingOutlined style={{ fontSize: 24, color: '#1890ff' }} />
              )}
              <div>
                <Title level={4} style={{ margin: 0 }}>
                  Audit #{auditId?.slice(0, 8)}...
                </Title>
                <Text type="secondary">
                  {progress?.message || 'Initializing scan...'}
                </Text>
              </div>
            </div>

            <Progress
              percent={progressPct}
              status={currentStage === 'failed' ? 'exception' : currentStage === 'completed' ? 'success' : 'active'}
              strokeColor={{ '0%': '#108ee9', '100%': '#87d068' }}
            />

            <Row gutter={16}>
              <Col span={8}>
                <Statistic
                  title="Elapsed"
                  value={Math.round(progress?.elapsed_seconds || 0)}
                  suffix="s"
                  prefix={<ClockCircleOutlined />}
                />
              </Col>
              <Col span={8}>
                <Statistic title="Stage" value={progressPct + '%'} />
              </Col>
              <Col span={8}>
                <Statistic title="Status" value={currentStage.toUpperCase()} />
              </Col>
            </Row>
          </Space>
        </Card>

        <Card title={<><FileSearchOutlined /> Scan Pipeline</>}>
          <Steps
            direction="vertical"
            current={currentStageIndex}
            status={currentStage === 'failed' ? 'error' : undefined}
            items={STAGES.map((stage, i) => ({
              title: stage.title,
              description: stage.desc,
              icon: i < currentStageIndex
                ? <CheckCircleOutlined style={{ color: '#52c41a' }} />
                : i === currentStageIndex
                  ? <LoadingOutlined style={{ color: '#1890ff' }} />
                  : undefined,
            }))}
          />
        </Card>

        {currentStage !== 'completed' && (
          <Card>
            <Spin tip="Scanning your code with AI engines..." size="large" style={{ display: 'block', textAlign: 'center' }}>
              <div style={{ height: 40 }} />
            </Spin>
          </Card>
        )}
      </Space>
    </div>
  )
}
