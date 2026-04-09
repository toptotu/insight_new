import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Statistic, Table, Button, Typography, Space, Tag, Badge, Empty
} from 'antd'
import {
  SecurityScanOutlined, BugOutlined, CheckCircleOutlined, ClockCircleOutlined, PlusOutlined
} from '@ant-design/icons'
import { auditApi } from '../../services/api'

const { Title, Text } = Typography

export default function DashboardPage() {
  const navigate = useNavigate()
  const [tasks, setTasks] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    auditApi.list(0, 10).then((res) => {
      setTasks(res.data)
    }).catch(() => {}).finally(() => setLoading(false))
  }, [])

  const stats = {
    total: tasks.length,
    completed: tasks.filter((t) => t.status === 'completed').length,
    running: tasks.filter((t) => t.status === 'running').length,
    failed: tasks.filter((t) => t.status === 'failed').length,
  }

  const columns = [
    {
      title: 'Target',
      dataIndex: 'target_path',
      render: (p: string) => <Text code ellipsis style={{ maxWidth: 250 }}>{p.split('/').pop()}</Text>,
    },
    { title: 'Type', dataIndex: 'project_type', render: (t: string) => t ? <Tag>{t}</Tag> : '–' },
    {
      title: 'Status',
      dataIndex: 'status',
      render: (s: string) => {
        const map: Record<string, any> = {
          completed: 'success', running: 'processing', failed: 'error', queued: 'warning',
        }
        return <Badge status={map[s] || 'default'} text={s} />
      },
    },
    {
      title: 'Duration',
      dataIndex: 'scan_duration',
      render: (d: number) => d ? `${Math.round(d)}s` : '–',
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      render: (d: string) => d ? new Date(d).toLocaleString() : '–',
    },
    {
      title: 'Action',
      render: (_: any, r: any) => (
        <Space>
          {r.status === 'running' && (
            <Button size="small" onClick={() => navigate(`/audit/${r.id}`)}>View Progress</Button>
          )}
          {r.status === 'completed' && (
            <Button size="small" type="primary" onClick={() => navigate(`/report/${r.id}`)}>View Report</Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '24px 16px' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <Title level={2} style={{ margin: 0 }}>
              <SecurityScanOutlined style={{ marginRight: 8 }} />
              AI Audit Dashboard
            </Title>
            <Text type="secondary">Multi-scanner AI security audit system</Text>
          </div>
          <Button type="primary" size="large" icon={<PlusOutlined />} onClick={() => navigate('/submit')}>
            New Audit
          </Button>
        </div>

        <Row gutter={16}>
          <Col span={6}>
            <Card>
              <Statistic title="Total Audits" value={stats.total} prefix={<SecurityScanOutlined />} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="Completed" value={stats.completed} valueStyle={{ color: '#52c41a' }}
                prefix={<CheckCircleOutlined />} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="Running" value={stats.running} valueStyle={{ color: '#1890ff' }}
                prefix={<ClockCircleOutlined />} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="Failed" value={stats.failed} valueStyle={{ color: '#ff4d4f' }}
                prefix={<BugOutlined />} />
            </Card>
          </Col>
        </Row>

        <Card
          title="Recent Audits"
          extra={<Button type="link" onClick={() => navigate('/submit')}>+ New Audit</Button>}
          loading={loading}
        >
          {tasks.length > 0 ? (
            <Table
              dataSource={tasks}
              columns={columns}
              rowKey="id"
              pagination={false}
              size="middle"
            />
          ) : (
            <Empty
              description="No audits yet"
              image={Empty.PRESENTED_IMAGE_SIMPLE}
            >
              <Button type="primary" onClick={() => navigate('/submit')}>Start Your First Audit</Button>
            </Empty>
          )}
        </Card>
      </Space>
    </div>
  )
}
