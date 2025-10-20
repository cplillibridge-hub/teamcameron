import React, { useState, useEffect } from 'react';

function Dashboard() {
  const [stats, setStats] = useState({
    totalLeads: 0,
    totalClients: 0,
    activeClients: 0,
    newLeads: 0
  });
  const [recentLeads, setRecentLeads] = useState([]);
  const [recentClients, setRecentClients] = useState([]);

  useEffect(() => {
    fetchStats();
    fetchRecentData();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await fetch('/api/dashboard/stats');
      const data = await response.json();
      setStats(data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const fetchRecentData = async () => {
    try {
      const [leadsRes, clientsRes] = await Promise.all([
        fetch('/api/leads'),
        fetch('/api/clients')
      ]);
      const leads = await leadsRes.json();
      const clients = await clientsRes.json();
      setRecentLeads(leads.slice(0, 5));
      setRecentClients(clients.slice(0, 5));
    } catch (error) {
      console.error('Error fetching recent data:', error);
    }
  };

  return (
    <div className="dashboard">
      <h2>Dashboard</h2>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{stats.totalLeads}</div>
          <div className="stat-label">Total Leads</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.newLeads}</div>
          <div className="stat-label">New Leads</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.totalClients}</div>
          <div className="stat-label">Total Clients</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.activeClients}</div>
          <div className="stat-label">Active Clients</div>
        </div>
      </div>

      <div className="dashboard-grid">
        <div className="dashboard-section">
          <h3>Recent Leads</h3>
          {recentLeads.length === 0 ? (
            <p className="empty-state">No leads yet</p>
          ) : (
            <div className="recent-list">
              {recentLeads.map(lead => (
                <div key={lead.id} className="recent-item">
                  <div className="recent-item-name">
                    {lead.first_name} {lead.last_name}
                  </div>
                  <div className="recent-item-detail">{lead.email}</div>
                  <span className={`status-badge status-${lead.status}`}>
                    {lead.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="dashboard-section">
          <h3>Recent Clients</h3>
          {recentClients.length === 0 ? (
            <p className="empty-state">No clients yet</p>
          ) : (
            <div className="recent-list">
              {recentClients.map(client => (
                <div key={client.id} className="recent-item">
                  <div className="recent-item-name">
                    {client.first_name} {client.last_name}
                  </div>
                  <div className="recent-item-detail">
                    {client.loan_amount ? `$${Number(client.loan_amount).toLocaleString()}` : 'No amount'}
                  </div>
                  <span className={`status-badge status-${client.status}`}>
                    {client.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
