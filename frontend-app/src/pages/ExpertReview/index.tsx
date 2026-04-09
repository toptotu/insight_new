import { useEffect, useState, useCallback } from 'react'
import {
  Card, Table, Button, Select, Form, Input, Typography,
  Space, Tag, message, Modal, Row, Col, Statistic, Badge, Divider, Alert
} from 'antd'
import {
  CheckOutlined, CloseOutlined, QuestionOutlined, AuditOutlined
} from '@ant-design/icons'
import { reviewApi } from '../../services/api'
import { SeverityBadge } from '../../components/SeverityBadge'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input
const { Option } = Select

const VERDICT_CONFIG: Record<string, { label: string; color: string; icon: React.ReactNode }> = {
  true_positive: { label: 'True Positive', color: '#52c41a', icon: <CheckOutlined /> },
  false_positive: { label: 'False Positive', color: '#ff4d4f', icon: <CloseOutlined /> },
  by_design: { label: 'By Design', color: '#fa8c16', icon: <QuestionOutlined /> },
  needs_more_info: { label: 'Needs More Info', color: '#1890ff', icon: <QuestionOutlined /> },
}

export default function ExpertReviewPage() {
  const [tasks, setTasks] = useState<any[]>([])
  const [stats, setStats] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [selectedTask, setSelectedTask] = useState<any>(null)
  const [annotating, setAnnotating] = useState(false)
  const [filterStatus, setFilterStatus] = useState<string | undefined>('pending')
  const [form] = Form.useForm()

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const [tasksRes, statsRes] = await Promise.all([
        reviewApi.listTasks(filterStatus),
        reviewApi.getStats(),
      ])
      setTasks(tasksRes.data)
      setStats(statsRes.data)
    } catch {
      message.error('Failed to load review tasks')
    } finally {
      setLoading(false)
    }
  }, [filterStatus])

  useEffect(() => { loadData() }, [loadData])

  const handleAnnotate = async (values: any) => {
    if (!selectedTask) return
    setAnnotating(true)
    try {
      await reviewApi.annotate(selectedTask.id, {
        verdict: values.verdict,
        corrected_severity: values.corrected_severity || undefined,
        corrected_description: values.corrected_description || undefined,
        fix_recommendation: values.fix_recommendation || undefined,
        reviewer_id: values.reviewer_id || 'expert',
      })
      message.success('Annotation submitted successfully')
      setSelectedTask(null)
      form.resetFields()
      loadData()
    } catch {
      message.error('Failed to submit annotation')
    } finally {
      setAnnotating(false)
    }
  }

  const columns = [
    {
      title: 'Priority',
      dataIndex: 'priority',
      width: 80,
      render: (p: string) => <Tag color={p === 'high' ? 'red' : p === 'medium' ? 'orange' : 'blue'}>{p?.toUpperCase()}</Tag>,
    },
    {
      title: 'Finding',
      dataIndex: 'finding',
      render: (f: any) => f ? (
        <Space direction="vertical" size={2}>
          <Text strong>{f.title}</Text>
          <Space><SeverityBadge severity={f.severity} /><Tag>{f.category}</Tag></Space>
        </Space>
      ) : <Text type="secondary">–</Text>,
    },
    {
      title: 'Trigger Reason',
      dataIndex: 'trigger_reason',
      render: (r: string) => <Text type="secondary">{r || '–'}</Text>,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      render: (s: string) => (
        <Badge
          status={s === 'completed' ? 'success' : s === 'pending' ? 'processing' : 'default'}
          text={s}
        />
      ),
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      render: (d: string) => d ? new Date(d).toLocaleString() : '-',
    },
    {
      title: 'Action',
      render: (_: any, record: any) =>
        record.status === 'pending' ? (
          <Button
            type="primary"
            size="small"
            icon={<AuditOutlined />}
            onClick={() => {
              setSelectedTask(record)
              form.resetFields()
            }}
          >
            Review
          </Button>
        ) : <Tag color="green">Done</Tag>,
    },
  ]

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '24px 16px' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Title level={2}><AuditOutlined style={{ marginRight: 8 }} />Expert Review</Title>
          <Select
            value={filterStatus}
            onChange={setFilterStatus}
            style={{ width: 160 }}
            allowClear
            placeholder="All statuses"
          >
            <Option value="pending">Pending</Option>
            <Option value="completed">Completed</Option>
          </Select>
        </div>

        {stats && (
          <Row gutter={16}>
            <Col span={6}><Card><Statistic title="Total Tasks" value={stats.total} /></Card></Col>
            <Col span={6}><Card><Statistic title="Pending" value={stats.pending} valueStyle={{ color: '#fa8c16' }} /></Card></Col>
            <Col span={6}><Card><Statistic title="Completed" value={stats.completed} valueStyle={{ color: '#52c41a' }} /></Card></Col>
            <Col span={6}><Card><Statistic title="Completion Rate" value={(stats.completion_rate * 100).toFixed(0)} suffix="%" /></Card></Col>
          </Row>
        )}

        <Alert
          type="info"
          message="Expert Review helps improve the AI model by labeling True Positives and False Positives. Your annotations are automatically fed back into the knowledge base."
          showIcon
        />

        <Card title="Review Task Queue" loading={loading}>
          <Table
            dataSource={tasks}
            columns={columns}
            rowKey="id"
            pagination={{ pageSize: 10 }}
            locale={{ emptyText: filterStatus === 'pending' ? 'No pending review tasks' : 'No tasks found' }}
          />
        </Card>
      </Space>

      <Modal
        title="Submit Expert Annotation"
        open={!!selectedTask}
        onCancel={() => setSelectedTask(null)}
        footer={null}
        width={640}
      >
        {selectedTask?.finding && (
          <Card size="small" style={{ marginBottom: 16, background: '#fafafa' }}>
            <Space direction="vertical" size={4} style={{ width: '100%' }}>
              <Text strong>{selectedTask.finding.title}</Text>
              <Space><SeverityBadge severity={selectedTask.finding.severity} /><Tag>{selectedTask.finding.category}</Tag></Space>
              <Paragraph style={{ marginBottom: 0 }}>{selectedTask.finding.description}</Paragraph>
              {selectedTask.finding.location?.file && (
                <Text type="secondary" code>{selectedTask.finding.location.file}:{selectedTask.finding.location.line}</Text>
              )}
            </Space>
          </Card>
        )}

        <Form form={form} layout="vertical" onFinish={handleAnnotate}>
          <Form.Item name="verdict" label="Verdict" rules={[{ required: true }]}>
            <Select placeholder="Select your verdict" size="large">
              {Object.entries(VERDICT_CONFIG).map(([k, v]) => (
                <Option key={k} value={k}>
                  <Space>{v.icon}<span style={{ color: v.color }}>{v.label}</span></Space>
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="corrected_severity" label="Corrected Severity (optional)">
            <Select allowClear placeholder="Keep original">
              {['critical', 'high', 'medium', 'low', 'informational'].map((s) => (
                <Option key={s} value={s}>{s.toUpperCase()}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="fix_recommendation" label="Fix Recommendation">
            <TextArea rows={3} placeholder="Your recommended fix..." />
          </Form.Item>
          <Form.Item name="reviewer_id" label="Reviewer ID" initialValue="expert">
            <Input placeholder="Your reviewer ID" />
          </Form.Item>
          <Divider />
          <Row gutter={8}>
            <Col span={12}>
              <Button block onClick={() => setSelectedTask(null)}>Cancel</Button>
            </Col>
            <Col span={12}>
              <Button type="primary" block htmlType="submit" loading={annotating}>
                Submit Annotation
              </Button>
            </Col>
          </Row>
        </Form>
      </Modal>
    </div>
  )
}
