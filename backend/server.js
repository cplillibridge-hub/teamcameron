const express = require('express');
const cors = require('cors');
const bodyParser = require('body-parser');
const db = require('./database');

const app = express();
const PORT = process.env.PORT || 3001;

// Middleware
app.use(cors());
app.use(bodyParser.json());

// ===== LEADS ENDPOINTS =====

// Get all leads
app.get('/api/leads', (req, res) => {
  try {
    const leads = db.prepare('SELECT * FROM leads ORDER BY created_at DESC').all();
    res.json(leads);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get single lead
app.get('/api/leads/:id', (req, res) => {
  try {
    const lead = db.prepare('SELECT * FROM leads WHERE id = ?').get(req.params.id);
    if (!lead) {
      return res.status(404).json({ error: 'Lead not found' });
    }
    res.json(lead);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Create lead
app.post('/api/leads', (req, res) => {
  try {
    const { first_name, last_name, email, phone, status, source, loan_amount, property_address, notes } = req.body;

    const stmt = db.prepare(`
      INSERT INTO leads (first_name, last_name, email, phone, status, source, loan_amount, property_address, notes)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    const result = stmt.run(first_name, last_name, email, phone, status || 'new', source, loan_amount, property_address, notes);

    // Log activity
    db.prepare(`
      INSERT INTO activities (entity_type, entity_id, activity_type, description)
      VALUES (?, ?, ?, ?)
    `).run('lead', result.lastInsertRowid, 'created', 'Lead created');

    res.status(201).json({ id: result.lastInsertRowid, message: 'Lead created successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Update lead
app.put('/api/leads/:id', (req, res) => {
  try {
    const { first_name, last_name, email, phone, status, source, loan_amount, property_address, notes } = req.body;

    const stmt = db.prepare(`
      UPDATE leads
      SET first_name = ?, last_name = ?, email = ?, phone = ?, status = ?,
          source = ?, loan_amount = ?, property_address = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    const result = stmt.run(first_name, last_name, email, phone, status, source, loan_amount, property_address, notes, req.params.id);

    if (result.changes === 0) {
      return res.status(404).json({ error: 'Lead not found' });
    }

    // Log activity
    db.prepare(`
      INSERT INTO activities (entity_type, entity_id, activity_type, description)
      VALUES (?, ?, ?, ?)
    `).run('lead', req.params.id, 'updated', 'Lead updated');

    res.json({ message: 'Lead updated successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Delete lead
app.delete('/api/leads/:id', (req, res) => {
  try {
    const stmt = db.prepare('DELETE FROM leads WHERE id = ?');
    const result = stmt.run(req.params.id);

    if (result.changes === 0) {
      return res.status(404).json({ error: 'Lead not found' });
    }

    res.json({ message: 'Lead deleted successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Convert lead to client
app.post('/api/leads/:id/convert', (req, res) => {
  try {
    const lead = db.prepare('SELECT * FROM leads WHERE id = ?').get(req.params.id);

    if (!lead) {
      return res.status(404).json({ error: 'Lead not found' });
    }

    const { loan_type, interest_rate, closing_date } = req.body;

    // Create client from lead
    const stmt = db.prepare(`
      INSERT INTO clients (first_name, last_name, email, phone, loan_amount, loan_type,
                          property_address, interest_rate, closing_date, notes)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    const result = stmt.run(
      lead.first_name, lead.last_name, lead.email, lead.phone,
      lead.loan_amount, loan_type, lead.property_address,
      interest_rate, closing_date, lead.notes
    );

    // Delete the lead
    db.prepare('DELETE FROM leads WHERE id = ?').run(req.params.id);

    // Log activity
    db.prepare(`
      INSERT INTO activities (entity_type, entity_id, activity_type, description)
      VALUES (?, ?, ?, ?)
    `).run('client', result.lastInsertRowid, 'converted', 'Converted from lead');

    res.status(201).json({ id: result.lastInsertRowid, message: 'Lead converted to client successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// ===== CLIENTS ENDPOINTS =====

// Get all clients
app.get('/api/clients', (req, res) => {
  try {
    const clients = db.prepare('SELECT * FROM clients ORDER BY created_at DESC').all();
    res.json(clients);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get single client
app.get('/api/clients/:id', (req, res) => {
  try {
    const client = db.prepare('SELECT * FROM clients WHERE id = ?').get(req.params.id);
    if (!client) {
      return res.status(404).json({ error: 'Client not found' });
    }
    res.json(client);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Create client
app.post('/api/clients', (req, res) => {
  try {
    const { first_name, last_name, email, phone, status, loan_amount, loan_type,
            property_address, interest_rate, closing_date, notes } = req.body;

    const stmt = db.prepare(`
      INSERT INTO clients (first_name, last_name, email, phone, status, loan_amount,
                          loan_type, property_address, interest_rate, closing_date, notes)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    const result = stmt.run(first_name, last_name, email, phone, status || 'active',
                           loan_amount, loan_type, property_address, interest_rate, closing_date, notes);

    // Log activity
    db.prepare(`
      INSERT INTO activities (entity_type, entity_id, activity_type, description)
      VALUES (?, ?, ?, ?)
    `).run('client', result.lastInsertRowid, 'created', 'Client created');

    res.status(201).json({ id: result.lastInsertRowid, message: 'Client created successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Update client
app.put('/api/clients/:id', (req, res) => {
  try {
    const { first_name, last_name, email, phone, status, loan_amount, loan_type,
            property_address, interest_rate, closing_date, notes } = req.body;

    const stmt = db.prepare(`
      UPDATE clients
      SET first_name = ?, last_name = ?, email = ?, phone = ?, status = ?,
          loan_amount = ?, loan_type = ?, property_address = ?, interest_rate = ?,
          closing_date = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `);

    const result = stmt.run(first_name, last_name, email, phone, status, loan_amount,
                           loan_type, property_address, interest_rate, closing_date, notes, req.params.id);

    if (result.changes === 0) {
      return res.status(404).json({ error: 'Client not found' });
    }

    // Log activity
    db.prepare(`
      INSERT INTO activities (entity_type, entity_id, activity_type, description)
      VALUES (?, ?, ?, ?)
    `).run('client', req.params.id, 'updated', 'Client updated');

    res.json({ message: 'Client updated successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Delete client
app.delete('/api/clients/:id', (req, res) => {
  try {
    const stmt = db.prepare('DELETE FROM clients WHERE id = ?');
    const result = stmt.run(req.params.id);

    if (result.changes === 0) {
      return res.status(404).json({ error: 'Client not found' });
    }

    res.json({ message: 'Client deleted successfully' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// ===== DASHBOARD/STATISTICS ENDPOINTS =====

// Get dashboard statistics
app.get('/api/dashboard/stats', (req, res) => {
  try {
    const totalLeads = db.prepare('SELECT COUNT(*) as count FROM leads').get().count;
    const totalClients = db.prepare('SELECT COUNT(*) as count FROM clients').get().count;
    const activeClients = db.prepare("SELECT COUNT(*) as count FROM clients WHERE status = 'active'").get().count;
    const newLeads = db.prepare("SELECT COUNT(*) as count FROM leads WHERE status = 'new'").get().count;

    res.json({
      totalLeads,
      totalClients,
      activeClients,
      newLeads
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get activities for an entity
app.get('/api/activities/:entityType/:entityId', (req, res) => {
  try {
    const activities = db.prepare(`
      SELECT * FROM activities
      WHERE entity_type = ? AND entity_id = ?
      ORDER BY created_at DESC
    `).all(req.params.entityType, req.params.entityId);

    res.json(activities);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Health check
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', message: 'Mortgage CRM API is running' });
});

// Start server
app.listen(PORT, () => {
  console.log(`Mortgage CRM API server running on port ${PORT}`);
});
