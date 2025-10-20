# Mortgage CRM Application

A simple and efficient Customer Relationship Management (CRM) system built specifically for mortgage professionals to track leads and manage active clients.

## Features

### Lead Management
- Add, edit, and delete leads
- Track lead information including:
  - Contact details (name, email, phone)
  - Lead status (new, contacted, qualified, not interested)
  - Lead source tracking
  - Loan amount and property address
  - Notes and additional information
- Convert leads to clients with mortgage-specific details

### Client Management
- Full CRUD operations for client records
- Track comprehensive mortgage information:
  - Loan type (Conventional, FHA, VA, USDA, Jumbo)
  - Loan amount and interest rate
  - Property address
  - Closing date
  - Client status (active, in-process, closed, inactive)
  - Notes and follow-ups

### Dashboard
- Quick overview of your business metrics:
  - Total leads count
  - New leads count
  - Total clients count
  - Active clients count
- Recent leads and clients at a glance

## Tech Stack

### Backend
- **Node.js** with **Express** - REST API server
- **SQLite** - Lightweight database (no external dependencies needed)
- **better-sqlite3** - Fast, synchronous SQLite3 bindings

### Frontend
- **React 18** - Modern UI library
- **React Router** - Client-side routing
- **Vite** - Fast build tool and dev server

## Prerequisites

- Node.js (v16 or higher)
- npm or yarn

## Installation & Setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd teamcameron
```

### 2. Set up the Backend

```bash
cd backend
npm install
npm start
```

The backend server will start on `http://localhost:3001`

The database will be automatically created on first run.

### 3. Set up the Frontend

Open a new terminal window:

```bash
cd frontend
npm install
npm run dev
```

The frontend will start on `http://localhost:3000`

## Usage

1. Open your browser and navigate to `http://localhost:3000`
2. You'll see the dashboard with statistics
3. Navigate to "Leads" to start adding your potential clients
4. Convert qualified leads to active clients
5. Manage your active clients in the "Clients" section

## Project Structure

```
teamcameron/
├── backend/
│   ├── database.js          # Database schema and initialization
│   ├── server.js            # Express API server and routes
│   ├── package.json
│   └── .gitignore
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx    # Dashboard view
│   │   │   ├── Leads.jsx        # Lead management
│   │   │   └── Clients.jsx      # Client management
│   │   ├── App.jsx              # Main app component
│   │   ├── App.css              # Application styles
│   │   ├── main.jsx             # React entry point
│   │   └── index.css            # Global styles
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── .gitignore
└── README.md
```

## API Endpoints

### Leads
- `GET /api/leads` - Get all leads
- `GET /api/leads/:id` - Get a specific lead
- `POST /api/leads` - Create a new lead
- `PUT /api/leads/:id` - Update a lead
- `DELETE /api/leads/:id` - Delete a lead
- `POST /api/leads/:id/convert` - Convert lead to client

### Clients
- `GET /api/clients` - Get all clients
- `GET /api/clients/:id` - Get a specific client
- `POST /api/clients` - Create a new client
- `PUT /api/clients/:id` - Update a client
- `DELETE /api/clients/:id` - Delete a client

### Dashboard
- `GET /api/dashboard/stats` - Get dashboard statistics

## Development

### Backend Development
```bash
cd backend
npm run dev  # Uses nodemon for auto-reload
```

### Frontend Development
```bash
cd frontend
npm run dev  # Vite dev server with hot reload
```

## Building for Production

### Frontend Build
```bash
cd frontend
npm run build
```

The built files will be in the `frontend/dist` directory.

## Database

The application uses SQLite, which stores data in a single file (`mortgage-crm.db`) in the backend directory. This file is automatically created when you first start the backend server.

To reset the database, simply delete the `mortgage-crm.db` file and restart the backend server.

## Future Enhancements

Potential features to add:
- User authentication and authorization
- Document upload and management
- Email integration
- Calendar and appointment scheduling
- Task and reminder system
- Reporting and analytics
- Export functionality (CSV, PDF)
- Search and filtering capabilities

## License

MIT

## Support

For issues or questions, please open an issue on the repository.
