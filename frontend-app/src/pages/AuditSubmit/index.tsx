import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Form, Input, Select, Button, Upload, Tabs, message,
  Space, Typography, Alert, Divider, Row, Col
} from 'antd'
import { UploadOutlined, SecurityScanOutlined, FolderOpenOutlined } from '@ant-design/icons'
import { auditApi } from '../../services/api'
import { useAuditStore } from '../../stores/auditStore'

const { Title, Text } = Typography
const { Option } = Select

const SCANNERS = [
  { label: 'Invariant Scanner (Pattern-based)', value: 'invariant' },
  { label: 'Project Type Scanner (Semgrep rules)', value: 'project_type' },
  { label: 'LLM Scanner (AI analysis)', value: 'llm' },
  { label: 'Multi-Agent Scanner (Multi-perspective AI)', value: 'multi_agent' },
  { label: 'RAG Scanner (Knowledge-based)', value: 'rag' },
]

export default function AuditSubmitPage() {
  const navigate = useNavigate()
  const setCurrentAuditId = useAuditStore((s) => s.setCurrentAuditId)
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [activeTab, setActiveTab] = useState('path')

  const handleSubmit = async (values: any) => {
    setLoading(true)
    try {
      let response

      if (activeTab === 'upload' && uploadFile) {
        const fd = new FormData()
        fd.append('file', uploadFile)
        if (values.project_type) fd.append('project_type', values.project_type)
        fd.append('scan_depth', values.scan_depth || 'standard')
        response = await auditApi.upload(fd)
      } else {
        response = await auditApi.submit({
          target_path: values.target_path,
          project_type: values.project_type || null,
          scan_depth: values.scan_depth || 'standard',
          priority: values.priority || 'medium',
          enabled_scanners: values.enabled_scanners?.length ? values.enabled_scanners : null,
        })
      }

      const { audit_id } = response.data
      setCurrentAuditId(audit_id)
      message.success('Audit task submitted successfully!')
      navigate(`/audit/${audit_id}`)
    } catch (err: any) {
      message.error(err.response?.data?.detail || 'Failed to submit audit')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 800, margin: '0 auto', padding: '24px 0' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <div>
          <Title level={2}>
            <SecurityScanOutlined style={{ marginRight: 8 }} />
            New Security Audit
          </Title>
          <Text type="secondary">
            Submit code for AI-powered security analysis using multi-scanner technology
          </Text>
        </div>

        <Alert
          type="info"
          message="Supported targets: local file path, directory path, or upload a single file"
          showIcon
        />

        <Card>
          <Tabs
            activeKey={activeTab}
            onChange={setActiveTab}
            items={[
              {
                key: 'path',
                label: <><FolderOpenOutlined /> Local Path</>,
                children: (
                  <Form.Item name="target_path" label="Target Path" style={{ marginBottom: 0 }}>
                    <Input
                      placeholder="/path/to/your/project or /path/to/file.sol"
                      size="large"
                    />
                  </Form.Item>
                ),
              },
              {
                key: 'upload',
                label: <><UploadOutlined /> Upload File</>,
                children: (
                  <Upload
                    beforeUpload={(file) => {
                      setUploadFile(file)
                      return false
                    }}
                    maxCount={1}
                    onRemove={() => setUploadFile(null)}
                  >
                    <Button icon={<UploadOutlined />} size="large">
                      Select Code File (.sol, .py, .js, .ts...)
                    </Button>
                  </Upload>
                ),
              },
            ]}
          />
        </Card>

        <Card title="Scan Configuration">
          <Form form={form} layout="vertical" onFinish={handleSubmit}>
            <Form.Item name="target_path" style={{ display: activeTab === 'path' ? 'block' : 'none' }}>
              <Input placeholder="/path/to/project" size="large" />
            </Form.Item>

            <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="project_type" label="Project Type">
                  <Select placeholder="Auto-detect" allowClear size="large">
                    <Option value="defi">DeFi / AMM</Option>
                    <Option value="nft">NFT</Option>
                    <Option value="bridge">Cross-chain Bridge</Option>
                    <Option value="governance">Governance</Option>
                    <Option value="generic">Generic</Option>
                  </Select>
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item name="scan_depth" label="Scan Depth" initialValue="standard">
                  <Select size="large">
                    <Option value="standard">Standard (Faster)</Option>
                    <Option value="deep">Deep (More thorough)</Option>
                  </Select>
                </Form.Item>
              </Col>
            </Row>

            <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="priority" label="Priority" initialValue="medium">
                  <Select size="large">
                    <Option value="high">High</Option>
                    <Option value="medium">Medium</Option>
                    <Option value="low">Low</Option>
                  </Select>
                </Form.Item>
              </Col>
            </Row>

            <Divider>Scanner Selection</Divider>
            <Form.Item
              name="enabled_scanners"
              label="Enabled Scanners (leave empty to use all available)"
            >
              <Select mode="multiple" placeholder="All available scanners" size="large">
                {SCANNERS.map((s) => (
                  <Option key={s.value} value={s.value}>{s.label}</Option>
                ))}
              </Select>
            </Form.Item>

            <Form.Item style={{ marginBottom: 0, marginTop: 16 }}>
              <Button
                type="primary"
                htmlType="submit"
                loading={loading}
                size="large"
                icon={<SecurityScanOutlined />}
                block
              >
                {loading ? 'Submitting...' : 'Start Security Audit'}
              </Button>
            </Form.Item>
          </Form>
        </Card>
      </Space>
    </div>
  )
}
