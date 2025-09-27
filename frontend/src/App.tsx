import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate } from 'react-router-dom';

import Dashboard from './pages/Dashboard';
import Log from './pages/Log';
import Templates from './pages/Templates';
import Analytics from './pages/Analytics';

/**
 * Root application component.
 *
 * Defines a simple layout with a persistent sidebar and routes for each page.
 */
export default function App() {
  return (
    <Router>
      <div className="flex h-screen">
        {/* Sidebar */}
        <aside className="bg-gray-900 text-white w-60 flex flex-col">
          <div className="p-4 text-xl font-bold border-b border-gray-700">
            Lifting Analytics
          </div>
          <nav className="flex-1 p-4 space-y-2">
            <Link
              to="/dashboard"
              className="block py-2 px-2 rounded hover:bg-gray-700 focus:outline-none focus:bg-gray-700"
            >
              Dashboard
            </Link>
            <Link
              to="/log"
              className="block py-2 px-2 rounded hover:bg-gray-700 focus:outline-none focus:bg-gray-700"
            >
              Log
            </Link>
            <Link
              to="/templates"
              className="block py-2 px-2 rounded hover:bg-gray-700 focus:outline-none focus:bg-gray-700"
            >
              Templates
            </Link>
            <Link
              to="/analytics"
              className="block py-2 px-2 rounded hover:bg-gray-700 focus:outline-none focus:bg-gray-700"
            >
              Analytics
            </Link>
          </nav>
        </aside>
        {/* Main content */}
        <main className="flex-1 bg-gray-100 overflow-y-auto">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/log" element={<Log />} />
            <Route path="/templates" element={<Templates />} />
            <Route path="/analytics" element={<Analytics />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}