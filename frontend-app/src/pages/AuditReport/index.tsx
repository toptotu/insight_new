import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import {
  Card, Table, Typography, Space, Tag, Row, Col, Statistic,
  Spin, Alert, Button, Progress, Empty
} from 'antd'
import {
  BugOutlined, WarningOutlined, InfoCircleOutlined, CheckCircleOutlined, DownloadOutlined
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { auditApi } from '../../services/api'
import { SeverityBadge } from '../../components/SeverityBadge'

const { Title, Text, Paragraph } = Typography

const SEV_COLORS: Record<string, string> = {
  critical: '#ff4d4f',
  high: '#fa8c16',
  medium: '#fadb14',
  low: '#52c41a',
  informational: '#d9d9d9',
}

const SEV_ICONS: Record<string, React.ReactNode> = {
  critical: <BugOutlined style={{ color: '#ff4d4f' }} />,
  high: <WarningOutlined style={{ color: '#fa8c16' }} />,
  medium: <WarningOutlined style={{ color: '#fadb14' }} />,
  low: <InfoCircleOutlined style={{ color: '#52c41a' }} />,
  informational: <InfoCircleOutlined />,
}

export default function AuditReportPage() {
  const { auditId } = useParams<{ auditId: string }>()
  const [report, setReport] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!auditId) return
    auditApi.getReport(auditId).then((res) => {
      setReport(res.data)
    }).catch((err) => {
      setError(err.response?.data?.detail || 'Failed to load report')
    }).finally(() => setLoading(false))
  }, [auditId])

  if (loading) return <Spin size="large" style={{ display: 'block', marginTop: 80, textAlign: 'center' }} />
  if (error) return <Alert type="error" message={error} style={{ margin: 24 }} />
  if (!report) return null

  const summary = report.summary || {}
  const findings = report.findings || []

  const pieData = ['critical', 'high', 'medium', 'low', 'informational']
    .filter((s) => summary[s] > 0)
    .map((s) => ({ name: s.toUpperCase(), value: summary[s], itemStyle: { color: SEV_COLORS[s] } }))

  const pieOption = {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['40%', '70%'],
      data: pieData,
      emphasis: { itemStyle: { shadowBlur: 10 } },
    }],
  }

  const columns = [
    {
      title: 'Severity',
      dataIndex: 'severity',
      width: 120,
      render: (s: string) => <SeverityBadge severity={s} />,
      sorter: (a: any, b: any) => {
        const order = ['critical', 'high', 'medium', 'low', 'informational']
        return order.indexOf(a.severity) - order.indexOf(b.severity)
      },
      filters: ['critical', 'high', 'medium', 'low', 'informational'].map((s) => ({ text: s.toUpperCase(), value: s })),
      onFilter: (v: any, r: any) => r.severity === v,
    },
    {
      title: 'Title',
      dataIndex: 'title',
      render: (t: string) => <Text strong>{t}</Text>,
    },
    {
      title: 'Category',
      dataIndex: 'category',
      render: (c: string) => <Tag>{c}</Tag>,
    },
    {
      title: 'Location',
      dataIndex: 'location',
      render: (loc: any) => loc ? `${loc.file}${loc.line ? `:${loc.line}` : ''}` : '-',
      ellipsis: true,
    },
    {
      title: 'Confidence',
      dataIndex: 'confidence',
      width: 120,
      render: (c: number) => <Progress percent={Math.round(c * 100)} size="small" />,
      sorter: (a: any, b: any) => a.confidence - b.confidence,
    },
    {
      title: 'Sources',
      dataIndex: 'sources',
      render: (ss: string[]) => (ss || []).map((s) => <Tag key={s} color="blue">{s}</Tag>),
    },
  ]

  const exportJSON = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `audit-${auditId?.slice(0, 8)}.json`
    a.click()
  }

  return (
    <div style={{ maxWidth: 1200, margin: '0 auto', padding: '24px 16px' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        {/* Header */}
        <Card>
          <Row justify="space-between" align="middle">
            <Col>
              <Title level={3} style={{ margin: 0 }}>
                <CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />
                Audit Report
              </Title>
              <Text type="secondary">
                Target: <Text code>{report.target}</Text> &nbsp;|&nbsp;
                Type: <Tag>{report.project_type || 'generic'}</Tag> &nbsp;|&nbsp;
                Duration: {Math.round(report.scan_duration_seconds || 0)}s
              </Text>
            </Col>
            <Col>
              <Button icon={<DownloadOutlined />} onClick={exportJSON}>Export JSON</Button>
            </Col>
          </Row>
        </Card>

        {/* Summary */}
        <Row gutter={16}>
          {['critical', 'high', 'medium', 'low', 'informational'].map((sev) => (
            <Col key={sev} flex={1}>
              <Card>
                <Statistic
                  title={<>{SEV_ICONS[sev]} {sev.toUpperCase()}</>}
                  value={summary[sev] || 0}
                  valueStyle={{ color: SEV_COLORS[sev] }}
                />
              </Card>
            </Col>
          ))}
          <Col flex={1}>
            <Card>
              <Statistic title="Total Findings" value={summary.total_findings || 0} />
            </Card>
          </Col>
        </Row>

        {/* Charts + Table */}
        <Row gutter={24}>
          <Col span={8}>
            <Card title="Severity Distribution" style={{ height: '100%' }}>
              {pieData.length > 0 ? (
                <ReactECharts option={pieOption} style={{ height: 250 }} />
              ) : (
                <Empty description="No findings" />
              )}
            </Card>
          </Col>
          <Col span={16}>
            <Card
              title={`Findings (${findings.length})`}
              extra={<Text type="secondary">Click row to expand details</Text>}
            >
              <Table
                dataSource={findings}
                columns={columns}
                rowKey="id"
                size="small"
                expandable={{
                  expandedRowRender: (record) => (
                    <div style={{ padding: '12px 0' }}>
                      <Paragraph><Text strong>Description:</Text> {record.description}</Paragraph>
                      {record.impact && <Paragraph><Text strong>Impact:</Text> {record.impact}</Paragraph>}
                      {record.recommendation && (
                        <Paragraph><Text strong>Recommendation:</Text> {record.recommendation}</Paragraph>
                      )}
                      {record.poc && (
                        <>
                          <Text strong>Proof of Concept:</Text>
                          <pre style={{ background: '#f5f5f5', padding: 12, borderRadius: 4, marginTop: 8, overflow: 'auto' }}>
                            {record.poc}
                          </pre>
                        </>
                      )}
                    </div>
                  ),
                }}
                pagination={{ pageSize: 10 }}
              />
            </Card>
          </Col>
        </Row>
      </Space>
    </div>
  )
}
