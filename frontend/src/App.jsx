import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import LandingPage from './components/LandingPage';
import Dashboard from './components/Dashboard';
import Leads from './components/Leads';
import Clients from './components/Clients';
import './App.css';

function App() {
  return (
    <Router>
      <div className="app">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/dashboard" element={
            <>
              <nav className="navbar">
                <div className="nav-brand">
                  <h1>Mortgage CRM</h1>
                </div>
                <div className="nav-links">
                  <Link to="/dashboard" className="nav-link">Dashboard</Link>
                  <Link to="/leads" className="nav-link">Leads</Link>
                  <Link to="/clients" className="nav-link">Clients</Link>
                </div>
              </nav>
              <main className="main-content">
                <Dashboard />
              </main>
            </>
          } />
          <Route path="/leads" element={
            <>
              <nav className="navbar">
                <div className="nav-brand">
                  <h1>Mortgage CRM</h1>
                </div>
                <div className="nav-links">
                  <Link to="/dashboard" className="nav-link">Dashboard</Link>
                  <Link to="/leads" className="nav-link">Leads</Link>
                  <Link to="/clients" className="nav-link">Clients</Link>
                </div>
              </nav>
              <main className="main-content">
                <Leads />
              </main>
            </>
          } />
          <Route path="/clients" element={
            <>
              <nav className="navbar">
                <div className="nav-brand">
                  <h1>Mortgage CRM</h1>
                </div>
                <div className="nav-links">
                  <Link to="/dashboard" className="nav-link">Dashboard</Link>
                  <Link to="/leads" className="nav-link">Leads</Link>
                  <Link to="/clients" className="nav-link">Clients</Link>
                </div>
              </nav>
              <main className="main-content">
                <Clients />
              </main>
            </>
          } />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
