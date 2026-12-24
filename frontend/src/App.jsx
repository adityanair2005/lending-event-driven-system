import { useEffect, useState } from 'react'
import {
  LayoutDashboard, ShoppingBag, Workflow, ShieldAlert,
  ChartNoAxesCombined, ArchiveRestore, Server,
  Plus, RefreshCw, Search, X, Wallet,
  CheckCircle2, Clock, ArrowRight, Trash2, Menu
} from 'lucide-react'
import {
  ResponsiveContainer, BarChart, Bar, XAxis,
  YAxis, Tooltip, CartesianGrid, PieChart,
  Pie, Cell, Legend
} from 'recharts'
import './App.css'

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'Orders', icon: ShoppingBag },
  { name: 'Event Monitor', icon: Workflow },
  { name: 'Dead Letter Queue', icon: ShieldAlert },
  { name: 'Performance Analytics', icon: ChartNoAxesCombined },
  { name: 'Data Retention', icon: ArchiveRestore },
  { name: 'System Status', icon: Server }
]

const money = value => Number(value).toLocaleString('en-IN', {
  style: 'currency',
  currency: 'INR'
})

const formatDate = value => value
  ? new Date(value.endsWith('Z') ? value : value + 'Z').toLocaleString('en-IN')
  : '—'

async function api(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json' }
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : 'Request failed. Please check your input.'
    )
  }

  return data
}

async function fetchAll(path) {
  let results = []
  let page = 1

  while (true) {
    const separator = path.includes('?') ? '&' : '?'
    const data = await api(
      `${path}${separator}page=${page}&page_size=100`
    )

    results = [...results, ...data]

    if (data.length < 100) break

    page++
  }

  return results
}

function Status({ value }) {
  return (
    <span className={`status ${value?.toLowerCase().replaceAll('_', '-')}`}>
      {value}
    </span>
  )
}

function Metric({ title, value, icon: Icon, color, description }) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${color}`}>
        <Icon size={22} />
      </div>
      <div className="metric-label">{title}</div>
      <h2>{value}</h2>
      <small>{description}</small>
    </div>
  )
}

function App() {
  const [page, setPage] = useState('Dashboard')
  const [orders, setOrders] = useState([])
  const [events, setEvents] = useState([])
  const [deadLetters, setDeadLetters] = useState([])
  const [health, setHealth] = useState(false)
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('ALL')
  const [tablePage, setTablePage] = useState(1)
  const [eventPage, setEventPage] = useState(1)
  const [showForm, setShowForm] = useState(false)
  const [selectedOrder, setSelectedOrder] = useState(null)
  const [orderEvents, setOrderEvents] = useState([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const [form, setForm] = useState({
    customer_name: '',
    shop_name: '',
    amount: '',
    mode: 'async'
  })

  async function refresh() {
    try {
      const [orderData, eventData, deadData, healthData] =
        await Promise.all([
          fetchAll('/orders?include_deleted=true'),
          api(`/events?page=${eventPage}&page_size=100`),
          fetchAll('/dead-letter-queue'),
          api('/health')
        ])

      setOrders(orderData)
      setEvents(eventData)
      setDeadLetters(deadData)
      setHealth(healthData.status === 'healthy')
      setError('')
    } catch {
      setHealth(false)
      setError('Unable to connect to the backend. Check port 8020.')
    }
  }

  useEffect(() => {
    refresh()
    const timer = setInterval(refresh, 8000)

    return () => clearInterval(timer)
  }, [eventPage])

  useEffect(() => {
    setTablePage(1)
  }, [search, filter, page])

  useEffect(() => {
    if (!message) return

    const timer = setTimeout(() => setMessage(''), 4000)
    return () => clearTimeout(timer)
  }, [message])

  const activeOrders = orders.filter(o => !o.deleted_at)
  const deletedOrders = orders.filter(o => o.deleted_at)
  const fulfilled = activeOrders.filter(o => o.status === 'FULFILLED')
  const pending = activeOrders.filter(o => o.status === 'PENDING')
  const paid = activeOrders.filter(o => o.status === 'PAID')
  const totalAmount = activeOrders.reduce(
    (sum, order) => sum + Number(order.amount), 0
  )

  const statusData = [
    { name: 'Pending', value: pending.length },
    {
      name: 'Created',
      value: activeOrders.filter(o => o.status === 'CREATED').length
    },
    { name: 'Paid', value: paid.length },
    { name: 'Fulfilled', value: fulfilled.length }
  ]

  const modeData = [
    {
      name: 'Synchronous',
      Orders: activeOrders.filter(o => o.processing_mode === 'SYNC').length
    },
    {
      name: 'Asynchronous',
      Orders: activeOrders.filter(o => o.processing_mode === 'ASYNC').length
    }
  ]

  async function createOrder(e) {
    e.preventDefault()
    setBusy(true)

    try {
      const result = await api(`/orders/${form.mode}`, {
        method: 'POST',
        body: JSON.stringify({
          customer_name: form.customer_name,
          shop_name: form.shop_name,
          amount: Number(form.amount)
        })
      })

      setMessage(`Order #${result.id} created successfully.`)
      setShowForm(false)
      setForm({
        customer_name: '',
        shop_name: '',
        amount: '',
        mode: 'async'
      })

      await refresh()
    } catch (err) {
      setMessage(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function viewOrder(order) {
    try {
      const data = await api(`/orders/${order.id}/events`)
      setOrderEvents(data)
      setSelectedOrder(order)
    } catch (err) {
      setMessage(err.message)
    }
  }

  async function deleteOrder(id) {
    if (!window.confirm(`Soft delete order #${id}?`)) return

    try {
      await api(`/orders/${id}`, { method: 'DELETE' })
      setMessage('Order archived successfully.')
      await refresh()
    } catch (err) {
      setMessage(err.message)
    }
  }

  async function restoreOrder(id) {
    try {
      await api(`/orders/${id}/restore`, { method: 'PATCH' })
      setMessage(`Order #${id} restored successfully.`)
      await refresh()
    } catch (err) {
      setMessage(err.message)
    }
  }

  function OrderTable({ rows, archived = false }) {
    return (
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Order ID</th>
              <th>Customer</th>
              <th>Shop</th>
              <th>Amount</th>
              <th>Mode</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(order => (
              <tr key={order.id}>
                <td className="order-id">#{order.id}</td>
                <td>{order.customer_name}</td>
                <td>{order.shop_name}</td>
                <td>{money(order.amount)}</td>
                <td><span className="mode">{order.processing_mode}</span></td>
                <td><Status value={order.status} /></td>
                <td>
                  <div className="actions">
                    <button
                      className="icon-button"
                      title="View order"
                      onClick={() => viewOrder(order)}
                    >
                      <ArrowRight size={17} />
                    </button>

                    {archived ? (
                      <button
                        className="icon-button"
                        title="Restore order"
                        onClick={() => restoreOrder(order.id)}
                      >
                        <ArchiveRestore size={17} />
                      </button>
                    ) : (
                      <button
                        className="icon-button danger"
                        title="Soft delete"
                        disabled={order.status !== 'FULFILLED'}
                        onClick={() => deleteOrder(order.id)}
                      >
                        <Trash2 size={17} />
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}

            {!rows.length && (
              <tr><td colSpan="7" className="empty">No orders found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    )
  }

  const filteredOrders = activeOrders.filter(order => {
    const matchesSearch = [
      order.id, order.customer_name, order.shop_name
    ].some(value =>
      String(value).toLowerCase().includes(search.toLowerCase())
    )

    return matchesSearch &&
      (filter === 'ALL' || order.status === filter)
  })

  const pageCount = Math.max(1, Math.ceil(filteredOrders.length / 10))
  const currentTablePage = Math.min(tablePage, pageCount)

  return (
    <div className="app-shell">

      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="brand">
          <div className="brand-icon"><Wallet size={26} /></div>
          <div>
            <h1>LendFlow</h1>
            <span>Merchant operations</span>
          </div>
        </div>

        <nav>
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${page === name ? 'active' : ''}`}
              onClick={() => {
                setPage(name)
                setSidebarOpen(false)
              }}
            >
              <Icon size={19} />
              {name}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="connection">
            <span className={`dot ${health ? 'online' : 'offline'}`} />
            {health ? 'Backend connected' : 'Backend disconnected'}
          </div>
          <div className="profile">
            <div className="avatar">AN</div>
            <div>
              <strong>Aditya Nair</strong>
              <small>Administrator · Demo</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu icon-button"
              onClick={() => setSidebarOpen(!sidebarOpen)}
            >
              <Menu size={23} />
            </button>
            <span>Workspace / {page}</span>
          </div>

          <div className="actions">
            <button className="secondary-btn" onClick={refresh}>
              <RefreshCw size={16} /> Refresh
            </button>

            <button
              className="primary-btn"
              onClick={() => setShowForm(true)}
            >
              <Plus size={18} /> New Order
            </button>
          </div>
        </header>

        <div className="content">

          {error && <div className="error-banner">{error}</div>}

          {page === 'Dashboard' && (
            <>
              <div className="page-heading">
                <h1>Operations overview</h1>
                <p>Monitor your lending orders and event-driven operations.</p>
              </div>

              <div className="metrics-grid">
                <Metric
                  title="Total Orders"
                  value={activeOrders.length}
                  icon={ShoppingBag}
                  color="purple"
                  description="Active order records"
                />
                <Metric
                  title="Fulfilled Orders"
                  value={fulfilled.length}
                  icon={CheckCircle2}
                  color="green"
                  description="Successfully completed"
                />
                <Metric
                  title="Pending Orders"
                  value={pending.length}
                  icon={Clock}
                  color="orange"
                  description="Awaiting order processing"
                />
                <Metric
                  title="Total Order Value"
                  value={money(totalAmount)}
                  icon={Wallet}
                  color="blue"
                  description="Combined active order amount"
                />
              </div>

              <div className="chart-grid">
                <section className="panel">
                  <h3>Processing mode</h3>
                  <p className="muted">Synchronous vs asynchronous orders</p>

                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart data={modeData}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="Orders" fill="#7357ed" radius={[7, 7, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </section>

                <section className="panel">
                  <h3>Order distribution</h3>
                  <p className="muted">Current lifecycle status</p>

                  <ResponsiveContainer width="100%" height={260}>
                    <PieChart>
                      <Pie
                        data={statusData}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={60}
                        outerRadius={90}
                        paddingAngle={3}
                      >
                        {statusData.map((_, i) => (
                          <Cell
                            key={i}
                            fill={['#f59e0b', '#8b5cf6', '#3b82f6', '#10b981'][i]}
                          />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </section>
              </div>

              <section className="panel">
                <div className="panel-heading">
                  <h3>Recent orders</h3>
                  <button
                    className="secondary-btn"
                    onClick={() => setPage('Orders')}
                  >
                    View all <ArrowRight size={15} />
                  </button>
                </div>
                <OrderTable rows={activeOrders.slice(0, 6)} />
              </section>
            </>
          )}

          {page === 'Orders' && (
            <>
              <div className="page-heading">
                <h1>Order management</h1>
                <p>Create and manage merchant orders.</p>
              </div>

              <section className="panel">
                <div className="filters">
                  <div className="search-box">
                    <Search size={19} />
                    <input
                      placeholder="Search orders, customers or shops..."
                      value={search}
                      onChange={e => setSearch(e.target.value)}
                    />
                  </div>

                  <select
                    value={filter}
                    onChange={e => setFilter(e.target.value)}
                  >
                    {['ALL', 'PENDING', 'CREATED', 'PAID', 'FULFILLED'].map(
                      item => <option key={item}>{item}</option>
                    )}
                  </select>
                </div>

                <OrderTable rows={filteredOrders.slice(
                  (currentTablePage - 1) * 10,
                  currentTablePage * 10
                )} />

                <div className="pagination">
                  <span>{filteredOrders.length} orders</span>
                  <button
                    className="secondary-btn"
                    disabled={currentTablePage === 1}
                    onClick={() => setTablePage(currentTablePage - 1)}
                  >
                    Previous
                  </button>
                  <span>Page {currentTablePage} of {pageCount}</span>
                  <button
                    className="secondary-btn"
                    disabled={currentTablePage >= pageCount}
                    onClick={() => setTablePage(currentTablePage + 1)}
                  >
                    Next
                  </button>
                </div>
              </section>
            </>
          )}

          {page === 'Event Monitor' && (
            <>
              <div className="page-heading">
                <h1>Event monitor</h1>
                <p>Inspect persistent events and processing attempts.</p>
              </div>

              <div className="workflow">
                {['REQUESTED', 'CREATED', 'PAID', 'FULFILLED'].map((item, i) => (
                  <div className="workflow-step" key={item}>
                    <div>{i + 1}</div>
                    <strong>{item}</strong>
                  </div>
                ))}
              </div>

              <section className="panel">
                <h3>Event history</h3>

                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Order</th>
                        <th>Event Type</th>
                        <th>Status</th>
                        <th>Attempts</th>
                        <th>Created At</th>
                        <th>Last Error</th>
                      </tr>
                    </thead>
                    <tbody>
                      {events.map(event => (
                        <tr key={event.event_id}>
                          <td>#{event.order_id}</td>
                          <td>{event.event_type}</td>
                          <td><Status value={event.status} /></td>
                          <td>{event.attempts}/{event.max_attempts}</td>
                          <td>{formatDate(event.created_at)}</td>
                          <td>{event.last_error || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="pagination">
                  <button
                    className="secondary-btn"
                    disabled={eventPage === 1}
                    onClick={() => setEventPage(p => p - 1)}
                  >
                    Previous
                  </button>
                  Page {eventPage}
                  <button
                    className="secondary-btn"
                    disabled={events.length < 100}
                    onClick={() => setEventPage(p => p + 1)}
                  >
                    Next
                  </button>
                </div>
              </section>
            </>
          )}

          {page === 'Dead Letter Queue' && (
            <>
              <div className="page-heading">
                <h1>Dead letter queue</h1>
                <p>Inspect events that exceeded the maximum retry limit.</p>
              </div>

              <div className="metrics-grid">
                <Metric
                  title="Failed Events"
                  value={deadLetters.length}
                  icon={ShieldAlert}
                  color="orange"
                  description="Retained for investigation"
                />
              </div>

              <section className="panel">
                <h3>Failed messages</h3>

                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Order</th>
                        <th>Event Type</th>
                        <th>Attempts</th>
                        <th>Error</th>
                        <th>Failed At</th>
                      </tr>
                    </thead>
                    <tbody>
                      {deadLetters.map(event => (
                        <tr key={event.event_id}>
                          <td>#{event.order_id}</td>
                          <td>{event.event_type}</td>
                          <td>{event.attempts}</td>
                          <td className="error-text">{event.error_message}</td>
                          <td>{formatDate(event.failed_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}

          {page === 'Performance Analytics' && (
            <>
              <div className="page-heading">
                <h1>Performance analytics</h1>
                <p>Measured benchmark results from 24 December 2026.</p>
              </div>

              <div className="metrics-grid">
                <Metric title="Latency Reduction" value="91.09%" icon={Clock}
                  color="green" description="404 ms to 36 ms" />
                <Metric title="API Response Speed" value="11.22x"
                  icon={Workflow} color="purple" description="Before vs after" />
                <Metric title="Throughput Increase" value="37.39%"
                  icon={ChartNoAxesCombined} color="blue" description="6.66 to 9.15 req/s" />
                <Metric title="Fulfilled Benchmark Orders" value="447/447"
                  icon={CheckCircle2} color="green" description="Both load tests combined" />
              </div>

              <div className="chart-grid">
                <section className="panel">
                  <h3>API response latency (ms)</h3>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={[
                      { name: 'Average', Before: 404, After: 36 },
                      { name: 'Median', Before: 340, After: 27 },
                      { name: 'P95', Before: 970, After: 100 },
                      { name: 'P99', Before: 1879, After: 230 }
                    ]}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="Before" fill="#94a3b8" radius={[5, 5, 0, 0]} />
                      <Bar dataKey="After" fill="#7357ed" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </section>

                <section className="panel">
                  <h3>Request throughput (req/s)</h3>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={[
                      { name: 'Sync', Throughput: 6.66 },
                      { name: 'Async', Throughput: 9.15 }
                    ]}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="Throughput" fill="#10b981" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </section>
              </div>

              <section className="panel">
                <h3>End-to-end fulfillment time (ms)</h3>
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={[
                    { name: 'Average', Sync: 327.19, Async: 1005.19 },
                    { name: 'Median', Sync: 324.97, Async: 949.43 }
                  ]}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Sync" fill="#94a3b8" />
                    <Bar dataKey="Async" fill="#7357ed" />
                  </BarChart>
                </ResponsiveContainer>

                <div className="info-banner">
                  The event-driven architecture improves API responsiveness,
                  but complete fulfillment takes longer due to queue and polling overhead.
                </div>
              </section>
            </>
          )}

          {page === 'Data Retention' && (
            <>
              <div className="page-heading">
                <h1>Data retention</h1>
                <p>Manage archived orders and restore retained records.</p>
              </div>

              <div className="info-banner">
                Application retention policy: minimum seven years.
                Records are soft deleted and retained indefinitely.
              </div>

              <section className="panel">
                <h3>Archived orders ({deletedOrders.length})</h3>
                <OrderTable rows={deletedOrders} archived />
              </section>
            </>
          )}

          {page === 'System Status' && (
            <>
              <div className="page-heading">
                <h1>System status</h1>
                <p>Backend connectivity and architecture information.</p>
              </div>

              <section className="panel">
                <h3>Service information</h3>
                <div className="service-row">
                  <span>FastAPI Backend</span>
                  <Status value={health ? 'ONLINE' : 'OFFLINE'} />
                </div>
                <div className="service-row">
                  <span>MySQL Database</span>
                  <Status value={health ? 'CONNECTED' : 'UNKNOWN'} />
                </div>
                <div className="service-row">
                  <span>Event Queue</span><strong>MySQL persistent queue</strong>
                </div>
                <div className="service-row">
                  <span>Independent Workers</span><strong>3 configured</strong>
                </div>
                <div className="service-row">
                  <span>Maximum Attempts</span><strong>3</strong>
                </div>
                <div className="service-row">
                  <span>Retry Delays</span><strong>2s / 4s</strong>
                </div>
                <div className="service-row">
                  <span>Worker Recovery Lease</span><strong>10 seconds</strong>
                </div>
                <div className="service-row">
                  <span>Automated Tests</span><strong>25 passed (last run)</strong>
                </div>
                <div className="service-row">
                  <span>API Documentation</span>
                  <a href="http://127.0.0.1:8020/docs" target="_blank"
                    rel="noreferrer">Open Swagger</a>
                </div>
              </section>
            </>
          )}

          <footer>
            LendFlow · Stage 3 — System Design & Performance
          </footer>

        </div>
      </main>

      {message && <div className="toast">{message}</div>}

      {showForm && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="panel-heading">
              <h2>Create new order</h2>
              <button className="icon-button" onClick={() => setShowForm(false)}>
                <X size={22} />
              </button>
            </div>

            <form onSubmit={createOrder}>
              <label>Customer name</label>
              <input required minLength={2} maxLength={150}
                value={form.customer_name}
                onChange={e => setForm({ ...form, customer_name: e.target.value })}
                placeholder="Enter customer name" />

              <label>Shop name</label>
              <input required minLength={2} maxLength={150}
                value={form.shop_name}
                onChange={e => setForm({ ...form, shop_name: e.target.value })}
                placeholder="Enter shop name" />

              <label>Order amount (₹)</label>
              <input required type="number" min="0.01" step="0.01"
                value={form.amount}
                onChange={e => setForm({ ...form, amount: e.target.value })}
                placeholder="Enter amount" />

              <label>Processing mode</label>
              <select value={form.mode}
                onChange={e => setForm({ ...form, mode: e.target.value })}>
                <option value="async">Asynchronous — Event-driven</option>
                <option value="sync">Synchronous — Baseline</option>
              </select>

              <button className="primary-btn full" disabled={busy}>
                {busy ? 'Creating...' : 'Create Order'}
              </button>
            </form>
          </div>
        </div>
      )}

      {selectedOrder && (
        <div className="modal-overlay">
          <div className="modal detail-modal">
            <div className="panel-heading">
              <h2>Order #{selectedOrder.id}</h2>
              <button className="icon-button" onClick={() => setSelectedOrder(null)}>
                <X size={22} />
              </button>
            </div>

            <h3>{selectedOrder.customer_name}</h3>
            <p>{selectedOrder.shop_name}</p>
            <h2>{money(selectedOrder.amount)}</h2>
            <Status value={selectedOrder.status} />

            <div className="panel-heading">
              <h3>Event timeline</h3>
              <button className="secondary-btn" onClick={async () => {
                try {
                  const updated = await api(
                    `/orders/${selectedOrder.id}?include_deleted=true`
                  )
                  await viewOrder(updated)
                } catch (err) {
                  setMessage(err.message)
                }
              }}>
                <RefreshCw size={15} /> Refresh
              </button>
            </div>

            <div className="timeline">
              {orderEvents.map(event => (
                <div className="timeline-item" key={event.event_id}>
                  <div>
                    <strong>{event.event_type}</strong>
                    <p>{formatDate(event.created_at)}</p>
                    <small>Attempts: {event.attempts}</small>
                  </div>
                  <Status value={event.status} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

    </div>
  )
}

export default App