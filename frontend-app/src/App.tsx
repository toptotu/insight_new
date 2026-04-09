import { BrowserRouter, Routes, Route, Navigate, Link, useLocation } from 'react-router-dom'
import { Layout, Menu, Typography, ConfigProvider, theme } from 'antd'
import {
  DashboardOutlined, SecurityScanOutlined, DatabaseOutlined,
  TrophyOutlined, AuditOutlined, BugOutlined
} from '@ant-design/icons'
import DashboardPage from './pages/Dashboard'
import AuditSubmitPage from './pages/AuditSubmit'
import AuditProgressPage from './pages/AuditProgress'
import AuditReportPage from './pages/AuditReport'
import KnowledgeBasePage from './pages/KnowledgeBase'
import BenchmarkPage from './pages/Benchmark'
import ExpertReviewPage from './pages/ExpertReview'
import './App.css'

const { Header, Sider, Content } = Layout
const { Title } = Typography

const NAV_ITEMS = [
  { key: '/', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/submit', icon: <SecurityScanOutlined />, label: 'New Audit' },
  { key: '/knowledge', icon: <DatabaseOutlined />, label: 'Knowledge Base' },
  { key: '/benchmark', icon: <TrophyOutlined />, label: 'Benchmark' },
  { key: '/review', icon: <AuditOutlined />, label: 'Expert Review' },
]

function AppLayout() {
  const location = useLocation()
  const selectedKey = NAV_ITEMS.find((item) => location.pathname.startsWith(item.key) && item.key !== '/')?.key
    || (location.pathname === '/' ? '/' : undefined)

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        width={220}
        style={{
          background: '#001529',
          position: 'fixed',
          left: 0, top: 0, bottom: 0,
          overflow: 'auto',
          zIndex: 100,
        }}
      >
        <div style={{ padding: '20px 16px', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BugOutlined style={{ color: '#1890ff', fontSize: 20 }} />
            <Title level={5} style={{ color: '#fff', margin: 0 }}>AI Audit</Title>
          </div>
          <div style={{ color: 'rgba(255,255,255,0.45)', fontSize: 11, marginTop: 4 }}>
            Multi-Scanner Security Engine
          </div>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={selectedKey ? [selectedKey] : ['/']}
          style={{ background: 'transparent', border: 'none', marginTop: 8 }}
          items={NAV_ITEMS.map((item) => ({
            key: item.key,
            icon: item.icon,
            label: <Link to={item.key}>{item.label}</Link>,
          }))}
        />
      </Sider>

      <Layout style={{ marginLeft: 220 }}>
        <Header
          style={{
            background: '#fff',
            padding: '0 24px',
            display: 'flex',
            alignItems: 'center',
            borderBottom: '1px solid #f0f0f0',
            boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
          }}
        >
          <Title level={4} style={{ margin: 0, color: '#262626' }}>
            {NAV_ITEMS.find((i) => i.key === selectedKey)?.label || 'AI Audit System'}
          </Title>
        </Header>
        <Content style={{ background: '#f5f5f5', minHeight: 'calc(100vh - 64px)', overflowY: 'auto' }}>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/submit" element={<AuditSubmitPage />} />
            <Route path="/audit/:auditId" element={<AuditProgressPage />} />
            <Route path="/report/:auditId" element={<AuditReportPage />} />
            <Route path="/knowledge" element={<KnowledgeBasePage />} />
            <Route path="/benchmark" element={<BenchmarkPage />} />
            <Route path="/review" element={<ExpertReviewPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}

export default function App() {
  return (
    <ConfigProvider theme={{ algorithm: theme.defaultAlgorithm }}>
      <BrowserRouter>
        <AppLayout />
      </BrowserRouter>
    </ConfigProvider>
  )
}
