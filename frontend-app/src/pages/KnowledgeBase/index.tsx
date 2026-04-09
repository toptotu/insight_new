import { useEffect, useState } from 'react'
import {
  Card, Table, Button, Input, Modal, Form, Select, Typography,
  Space, Tag, message, Tabs, List, Avatar
} from 'antd'
import { PlusOutlined, SearchOutlined, DatabaseOutlined } from '@ant-design/icons'
import { knowledgeApi } from '../../services/api'
import { SeverityBadge } from '../../components/SeverityBadge'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input
const { Option } = Select

export default function KnowledgeBasePage() {
  const [vulns, setVulns] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [showAddModal, setShowAddModal] = useState(false)
  const [form] = Form.useForm()

  const loadVulns = async () => {
    setLoading(true)
    try {
      const res = await knowledgeApi.listVulnerabilities()
      setVulns(res.data)
    } catch {
      message.error('Failed to load vulnerabilities')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadVulns() }, [])

  const handleSearch = async () => {
    if (!searchQuery.trim()) return
    setSearching(true)
    try {
      const res = await knowledgeApi.search(searchQuery)
      setSearchResults(res.data.results)
    } catch {
      message.error('Search failed')
    } finally {
      setSearching(false)
    }
  }

  const handleAdd = async (values: any) => {
    try {
      await knowledgeApi.addVulnerability(values)
      message.success('Vulnerability added to knowledge base')
      setShowAddModal(false)
      form.resetFields()
      loadVulns()
    } catch {
      message.error('Failed to add vulnerability')
    }
  }

  const columns = [
    { title: 'Title', dataIndex: 'title', render: (t: string) => <Text strong>{t}</Text> },
    { title: 'Category', dataIndex: 'category', render: (c: string) => <Tag>{c}</Tag> },
    {
      title: 'Severity', dataIndex: 'severity',
      render: (s: string) => <SeverityBadge severity={s} />,
    },
    { title: 'Source', dataIndex: 'source', render: (s: string) => <Tag color="purple">{s}</Tag> },
    {
      title: 'Tags', dataIndex: 'tags',
      render: (tags: string[]) => (tags || []).map((t) => <Tag key={t}>{t}</Tag>),
    },
    {
      title: 'Added', dataIndex: 'created_at',
      render: (d: string) => d ? new Date(d).toLocaleDateString() : '-',
    },
  ]

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '24px 16px' }}>
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Title level={2}><DatabaseOutlined style={{ marginRight: 8 }} />Knowledge Base</Title>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setShowAddModal(true)}>
            Add Vulnerability
          </Button>
        </div>

        <Tabs
          items={[
            {
              key: 'list',
              label: 'Vulnerability Library',
              children: (
                <Card>
                  <Table
                    dataSource={vulns}
                    columns={columns}
                    rowKey="id"
                    loading={loading}
                    expandable={{
                      expandedRowRender: (r) => (
                        <div style={{ padding: 12 }}>
                          <Paragraph><Text strong>Description:</Text> {r.description}</Paragraph>
                          {r.code_pattern && (
                            <><Text strong>Pattern:</Text>
                              <pre style={{ background: '#f5f5f5', padding: 8, borderRadius: 4 }}>{r.code_pattern}</pre>
                            </>
                          )}
                        </div>
                      ),
                    }}
                    pagination={{ pageSize: 10 }}
                  />
                </Card>
              ),
            },
            {
              key: 'search',
              label: 'Semantic Search',
              children: (
                <Card>
                  <Space.Compact style={{ width: '100%', marginBottom: 16 }}>
                    <Input
                      placeholder="Enter code snippet or vulnerability description to search..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      onPressEnter={handleSearch}
                      size="large"
                    />
                    <Button
                      type="primary"
                      icon={<SearchOutlined />}
                      onClick={handleSearch}
                      loading={searching}
                      size="large"
                    >
                      Search
                    </Button>
                  </Space.Compact>
                  <List
                    loading={searching}
                    dataSource={searchResults}
                    renderItem={(item) => (
                      <List.Item>
                        <List.Item.Meta
                          avatar={<Avatar style={{ background: '#1890ff' }}>{item.category?.[0]?.toUpperCase()}</Avatar>}
                          title={<Space>{item.title} <SeverityBadge severity={item.severity} /></Space>}
                          description={item.description}
                        />
                      </List.Item>
                    )}
                    locale={{ emptyText: 'Enter a search query to find similar vulnerabilities' }}
                  />
                </Card>
              ),
            },
          ]}
        />
      </Space>

      <Modal
        title="Add Vulnerability to Knowledge Base"
        open={showAddModal}
        onCancel={() => setShowAddModal(false)}
        footer={null}
        width={680}
      >
        <Form form={form} layout="vertical" onFinish={handleAdd}>
          <Form.Item name="title" label="Title" rules={[{ required: true }]}>
            <Input placeholder="e.g. Reentrancy in withdraw function" />
          </Form.Item>
          <Form.Item name="category" label="Category" rules={[{ required: true }]}>
            <Input placeholder="e.g. reentrancy, access_control, integer_overflow" />
          </Form.Item>
          <Form.Item name="severity" label="Severity" initialValue="medium">
            <Select>
              <Option value="critical">Critical</Option>
              <Option value="high">High</Option>
              <Option value="medium">Medium</Option>
              <Option value="low">Low</Option>
              <Option value="informational">Informational</Option>
            </Select>
          </Form.Item>
          <Form.Item name="description" label="Description" rules={[{ required: true }]}>
            <TextArea rows={4} placeholder="Detailed vulnerability description" />
          </Form.Item>
          <Form.Item name="code_pattern" label="Code Pattern (optional)">
            <TextArea rows={3} placeholder="Code pattern that exhibits this vulnerability" />
          </Form.Item>
          <Form.Item name="fix_guidance" label="Fix Guidance">
            <TextArea rows={3} placeholder="How to fix this vulnerability" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>Add to Knowledge Base</Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
