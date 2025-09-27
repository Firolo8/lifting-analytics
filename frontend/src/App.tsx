import React, { useState, useEffect, FormEvent } from 'react';
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

interface Workout {
  id: number;
  date: string;
  exercise: string;
  sets: number;
  reps: number;
  weight: number;
  rpe?: number | null;
}

// Base URL for API requests is provided by Vite via environment variables
const API_BASE = import.meta.env.VITE_API_URL + '/api/v1';

export default function App() {
  const [workouts, setWorkouts] = useState<Workout[]>([]);
  const [form, setForm] = useState({
    date: '',
    exercise: '',
    sets: 1,
    reps: 1,
    weight: 0,
    rpe: 8,
  });

  // Fetch existing workouts on mount
  useEffect(() => {
    fetch(`${API_BASE}/workouts`)
      .then((res) => res.json())
      .then((data) => setWorkouts(data));
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setForm((prev) => ({
      ...prev,
      [name]: name === 'sets' || name === 'reps' || name === 'weight' || name === 'rpe' ? Number(value) : value,
    }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const response = await fetch(`${API_BASE}/workouts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    });
    if (response.ok) {
      const created = await response.json();
      setWorkouts((prev) => [...prev, created]);
      setForm({ date: '', exercise: '', sets: 1, reps: 1, weight: 0, rpe: 8 });
    }
  };

  // Simple 1RM estimator using Epley formula
  const estimate1RM = (weight: number, reps: number): number => {
    return weight * (1 + reps / 30);
  };

  // Prepare data for chart (weight vs. date) for a selected exercise (e.g., bench press)
  const chartData = workouts.map((w) => ({
    date: w.date,
    est1rm: estimate1RM(w.weight, w.reps),
  }));

  return (
    <div className="min-h-screen p-4 max-w-4xl mx-auto">
      <header className="mb-8">
        <h1 className="text-3xl font-bold text-center">Lifting Analytics</h1>
        <p className="text-center text-gray-600">Track your workouts and visualise your progress.</p>
      </header>

      <section className="mb-8 bg-white shadow p-4 rounded">
        <h2 className="text-xl font-semibold mb-4">Log a Workout</h2>
        <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="flex flex-col">
            <label htmlFor="date" className="text-sm font-medium">Date</label>
            <input
              id="date"
              name="date"
              type="date"
              value={form.date}
              onChange={handleChange}
              required
              className="border px-2 py-1 rounded"
            />
          </div>
          <div className="flex flex-col">
            <label htmlFor="exercise" className="text-sm font-medium">Exercise</label>
            <input
              id="exercise"
              name="exercise"
              type="text"
              value={form.exercise}
              onChange={handleChange}
              required
              placeholder="Bench Press"
              className="border px-2 py-1 rounded"
            />
          </div>
          <div className="flex flex-col">
            <label htmlFor="sets" className="text-sm font-medium">Sets</label>
            <input
              id="sets"
              name="sets"
              type="number"
              min={1}
              value={form.sets}
              onChange={handleChange}
              className="border px-2 py-1 rounded"
            />
          </div>
          <div className="flex flex-col">
            <label htmlFor="reps" className="text-sm font-medium">Reps</label>
            <input
              id="reps"
              name="reps"
              type="number"
              min={1}
              value={form.reps}
              onChange={handleChange}
              className="border px-2 py-1 rounded"
            />
          </div>
          <div className="flex flex-col">
            <label htmlFor="weight" className="text-sm font-medium">Weight (kg)</label>
            <input
              id="weight"
              name="weight"
              type="number"
              min={0}
              step={0.5}
              value={form.weight}
              onChange={handleChange}
              className="border px-2 py-1 rounded"
            />
          </div>
          <div className="flex flex-col">
            <label htmlFor="rpe" className="text-sm font-medium">RPE</label>
            <input
              id="rpe"
              name="rpe"
              type="number"
              min={0}
              max={10}
              step={0.5}
              value={form.rpe}
              onChange={handleChange}
              className="border px-2 py-1 rounded"
            />
          </div>
          <div className="flex items-end">
            <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition">Log Workout</button>
          </div>
        </form>
      </section>

      <section className="mb-8 bg-white shadow p-4 rounded">
        <h2 className="text-xl font-semibold mb-4">Workout History</h2>
        {workouts.length === 0 ? (
          <p className="text-gray-600">No workouts logged yet.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b">
                <th className="p-2">Date</th>
                <th className="p-2">Exercise</th>
                <th className="p-2">Sets×Reps</th>
                <th className="p-2">Weight</th>
                <th className="p-2">RPE</th>
                <th className="p-2">Est. 1RM</th>
              </tr>
            </thead>
            <tbody>
              {workouts.map((w) => (
                <tr key={w.id} className="border-b hover:bg-gray-50">
                  <td className="p-2 whitespace-nowrap">{w.date}</td>
                  <td className="p-2 whitespace-nowrap">{w.exercise}</td>
                  <td className="p-2 whitespace-nowrap">{w.sets}×{w.reps}</td>
                  <td className="p-2 whitespace-nowrap">{w.weight}</td>
                  <td className="p-2 whitespace-nowrap">{w.rpe ?? '-'}</td>
                  <td className="p-2 whitespace-nowrap">{estimate1RM(w.weight, w.reps).toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="bg-white shadow p-4 rounded mb-8">
        <h2 className="text-xl font-semibold mb-4">Estimated 1RM Over Time</h2>
        {chartData.length === 0 ? (
          <p className="text-gray-600">Log some workouts to see your progress.</p>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData} margin={{ top: 16, right: 16, bottom: 0, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis domain={[0, 'auto']} />
              <Tooltip formatter={(value: number) => value.toFixed(1)} />
              <Line type="monotone" dataKey="est1rm" stroke="#2563eb" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </section>
    </div>
  );
}