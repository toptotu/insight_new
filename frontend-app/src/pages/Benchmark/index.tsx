import { useEffect, useState } from 'react'
import { Card, Row, Col, Statistic, Table, Tag, Typography, Space, Empty, Spin } from 'antd'
import { TrophyOutlined, RiseOutlined, FallOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { benchmarkApi } from '../../services/api'

const { Title } = Typography

export default function BenchmarkPage() {
  const [reports, setReports] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    benchmarkApi.getTrend(30).then((res) => {
      setReports(res.data)
    }).catch(() => {}).finally(() => setLoading(false))
  }, [])

  if (loading) return <Spin size="large" style={{ display: 'block', marginTop: 80, textAlign: 'center' }} />

  const latest = reports[reports.length - 1]
  const latestMetrics = latest?.metrics || {}

  const trendOption = {
    tooltip: { trigger: 'axis' },
    legend: { data: ['Precision', 'Coverage Rate', 'Avg Confidence'] },
    xAxis: {
      type: 'category',
      data: reports.map((_r, i) => `Audit ${i + 1}`),
    },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      {
        name: 'Precision',
        type: 'line',
        smooth: true,
        data: reports.map((r) => r.metrics?.precision ?? null),
        itemStyle: { color: '#1890ff' },
      },
      {
        name: 'Coverage Rate',
        type: 'line',
        smooth: true,
        data: reports.map((r) => r.metrics?.coverage_rate ?? null),
        itemStyle: { color: '#52c41a' },
      },
      {
        name: 'Avg Confidence',
        type: 'line',
        smooth: true,
        data: reports.map((r) => r.metrics?.avg_confidence ?? null),
        itemStyle: { color: '#fa8c16' },
      },
    ],
  }

  const columns = [
    {
      title: 'Date',
      dataIndex: 'created_at',
      render: (d: string) => d ? new Date(d).toLocaleString() : '-',
    },
    { title: 'Audit ID', dataIndex: 'audit_id', render: (id: string) => id?.slice(0, 8) + '...' },
    {
      title: 'Precision',
      dataIndex: 'metrics',
      render: (m: any) => {
        const val = m?.precision ?? 0
        return <Statistic value={val} precision={2} valueStyle={{ color: val >= 0.8 ? '#52c41a' : '#ff4d4f', fontSize: 14 }} />
      },
    },
    {
      title: 'Total Findings',
      dataIndex: 'metrics',
      render: (m: any) => m?.total_findings ?? 0,
    },
    {
      title: 'Confirmed',
      dataIndex: 'metrics',
      render: (m: any) => m?.confirmed ?? 0,
    },
    {
      title: 'Alerts',
      dataIndex: 'alerts',
      render: (alerts: any[]) =>
        (alerts || []).length > 0
          ? <Tag color="red">{alerts.length} alert(s)</Tag>
          : <Tag color="green">OK</Tag>,
    },
  ]

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '24px 16px' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <Title level={2}><TrophyOutlined style={{ marginRight: 8 }} />Benchmark Dashboard</Title>

        {/* Latest Metrics */}
        <Row gutter={16}>
          {[
            { label: 'Precision', key: 'precision', threshold: 0.8 },
            { label: 'Coverage Rate', key: 'coverage_rate', threshold: 0.85 },
            { label: 'Avg Confidence', key: 'avg_confidence', threshold: 0.6 },
            { label: 'Total Audits', key: null },
          ].map((item) => (
            <Col key={item.label} span={6}>
              <Card>
                <Statistic
                  title={item.label}
                  value={item.key ? latestMetrics[item.key] ?? 0 : reports.length}
                  precision={item.key ? 2 : 0}
                  prefix={item.key && latestMetrics[item.key] >= (item.threshold || 0)
                    ? <RiseOutlined style={{ color: '#52c41a' }} />
                    : item.key ? <FallOutlined style={{ color: '#ff4d4f' }} /> : null}
                  valueStyle={{
                    color: item.key && latestMetrics[item.key] < (item.threshold || 0) ? '#ff4d4f' : '#262626'
                  }}
                />
              </Card>
            </Col>
          ))}
        </Row>

        {/* Trend Chart */}
        <Card title="Metric Trends (Recent Audits)">
          {reports.length > 0 ? (
            <ReactECharts option={trendOption} style={{ height: 300 }} />
          ) : (
            <Empty description="No benchmark data yet. Run some audits to see trends." />
          )}
        </Card>

        {/* History Table */}
        <Card title="Benchmark History">
          <Table
            dataSource={[...reports].reverse()}
            columns={columns}
            rowKey="id"
            pagination={{ pageSize: 10 }}
            locale={{ emptyText: 'No benchmark reports yet' }}
          />
        </Card>

        {/* Thresholds */}
        <Card title="Quality Thresholds">
          <Row gutter={16}>
            {[
              { metric: 'Precision', threshold: '≥ 80%', desc: 'Ratio of confirmed findings to total findings' },
              { metric: 'Coverage Rate', threshold: '≥ 85%', desc: 'Ratio of checklist items covered' },
              { metric: 'Consistency', threshold: '≥ 90%', desc: 'Jaccard similarity across repeated scans' },
            ].map((t) => (
              <Col key={t.metric} span={8}>
                <Card size="small" style={{ textAlign: 'center' }}>
                  <Statistic title={t.metric} value={t.threshold} valueStyle={{ fontSize: 20, color: '#1890ff' }} />
                  <Tag color="blue" style={{ marginTop: 8 }}>{t.desc}</Tag>
                </Card>
              </Col>
            ))}
          </Row>
        </Card>
      </Space>
    </div>
  )
}
