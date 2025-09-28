import React, { useEffect, useState } from 'react';
import {
  getOneRmTimeline,
  getVolume,
  getSetDistribution,
  getBwCaloriesOverlay,
  getWorkouts,
} from '../api/client';
import {
  LineChart,
  BarChart,
  PieChart,
  Line,
  Bar,
  Pie,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { Button } from '../components/ui/button';

interface ChartDataPoint {
  date: string;
  value: number;
  [key: string]: any;
}

/**
 * Analytics page displaying charts for one‑rep max timeline, weekly volume,
 * set distribution and bodyweight/calorie overlay.  Users can pick an
 * exercise to filter results.  Data is fetched from the backend
 * analytics endpoints and rendered with Recharts.  Loading and empty
 * states are handled gracefully.
 */
export default function Analytics() {
  const [exerciseId, setExerciseId] = useState<number | null>(null);
  const [exerciseOptions, setExerciseOptions] = useState<{ id: number; name: string }[]>([]);
  const [oneRmData, setOneRmData] = useState<ChartDataPoint[]>([]);
  const [volumeData, setVolumeData] = useState<{ period: string; volume: number }[]>([]);
  const [distData, setDistData] = useState<{ name: string; value: number }[]>([]);
  const [overlayData, setOverlayData] = useState<ChartDataPoint[]>([]);
  const [showAverage, setShowAverage] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // On mount, derive a list of exercises from existing workouts
  useEffect(() => {
    async function fetchExercises() {
      try {
        const workouts = await getWorkouts();
        const map = new Map<string, number>();
        let idCounter = 1;
        workouts.forEach((w) => {
          if (!map.has(w.exercise)) {
            map.set(w.exercise, idCounter++);
          }
        });
        const options = Array.from(map.entries()).map(([name, id]) => ({ id, name }));
        setExerciseOptions(options);
        // Default to the first exercise if available
        if (options.length > 0) {
          setExerciseId(options[0].id);
        }
      } catch {
        setExerciseOptions([]);
      }
    }
    fetchExercises();
  }, []);

  // Fetch analytics data whenever exerciseId or smoothing changes
  useEffect(() => {
    async function fetchData() {
      if (exerciseId === null) return;
      setLoading(true);
      setError(null);
      try {
        // One‑rep max timeline
        try {
          const timeline = await getOneRmTimeline(exerciseId);
          const formatted = (timeline ?? []).map((item: any) => ({
            date: item.date,
            value: item.value,
            source: item.source,
          }));
          setOneRmData(formatted);
        } catch (err: any) {
          setOneRmData([]);
        }

        // Weekly volume data (group by week)
        try {
          const volumes = await getVolume({ group_by: 'week', exercise_id: exerciseId });
          const formattedVolumes = (volumes ?? []).map((item: any) => ({
            period: item.week_start ?? item.week ?? item.date ?? '',
            volume: item.volume ?? 0,
          }));
          setVolumeData(formattedVolumes);
        } catch {
          setVolumeData([]);
        }

        // Set distribution
        try {
          const dist = await getSetDistribution({ exercise_id: exerciseId });
          const formattedDist = (dist ?? []).map((item: any) => ({
            name: item.bucket ?? item.name ?? '',
            value: item.count ?? item.value ?? 0,
          }));
          setDistData(formattedDist);
        } catch {
          setDistData([]);
        }

        // Bodyweight & calories overlay
        try {
          const overlay = await getBwCaloriesOverlay(
            showAverage ? { smooth: 7 } : undefined,
          );
          const formattedOverlay = (overlay ?? []).map((item: any) => ({
            date: item.date,
            bodyweight: item.bodyweight_kg ?? null,
            calories: item.calories ?? null,
            bodyweight_avg: item.bodyweight_avg ?? null,
            calories_avg: item.calories_avg ?? null,
          }));
          setOverlayData(formattedOverlay);
        } catch {
          setOverlayData([]);
        }
      } catch (err: any) {
        setError(err?.message ?? 'Failed to load analytics');
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [exerciseId, showAverage]);

  return (
    <div className="p-4 space-y-6" aria-label="Analytics page">
      <h1 className="text-2xl font-semibold">Analytics</h1>
      <div className="flex items-center space-x-4 mb-4">
        <label htmlFor="exercise" className="text-sm font-medium text-gray-700">
          Exercise
        </label>
        <select
          id="exercise"
          value={exerciseId ?? ''}
          onChange={(e) => setExerciseId(parseInt(e.target.value))}
          className="border border-gray-300 rounded p-2"
        >
          {exerciseOptions.map((opt) => (
            <option key={opt.id} value={opt.id}>
              {opt.name}
            </option>
          ))}
        </select>
        {/* Toggle for 7-day smoothing */}
        <label className="flex items-center space-x-1 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={showAverage}
            onChange={(e) => setShowAverage(e.target.checked)}
            className="mr-1"
          />
          <span>Show 7‑day average</span>
        </label>
      </div>
      {loading ? (
        <p className="text-gray-600">Loading analytics…</p>
      ) : error ? (
        <div className="text-red-600">{error}</div>
      ) : (
        <div className="space-y-8">
          {/* 1RM timeline chart */}
          <div>
            <h2 className="text-lg font-medium mb-2">1RM Timeline</h2>
            {oneRmData.length === 0 ? (
              <p className="text-gray-600">No 1RM data available.</p>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={oneRmData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <CartesianGrid strokeDasharray="3 3" />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="value" name="Est. 1RM" stroke="#8884d8" dot />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
          {/* Weekly volume chart */}
          <div>
            <h2 className="text-lg font-medium mb-2">Weekly Volume</h2>
            {volumeData.length === 0 ? (
              <p className="text-gray-600">No volume data available.</p>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={volumeData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                  <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <CartesianGrid strokeDasharray="3 3" />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="volume" name="Volume" fill="#82ca9d" />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
          {/* Set distribution chart */}
          <div>
            <h2 className="text-lg font-medium mb-2">Set Distribution</h2>
            {distData.length === 0 ? (
              <p className="text-gray-600">No set distribution data available.</p>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={distData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <CartesianGrid strokeDasharray="3 3" />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="value" name="Count" fill="#ffc658" />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
          {/* Bodyweight & calories overlay chart */}
          <div>
            <h2 className="text-lg font-medium mb-2">Bodyweight & Calories</h2>
            {overlayData.length === 0 ? (
              <p className="text-gray-600">No bodyweight or calorie data available.</p>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={overlayData} margin={{ top: 5, right: 50, bottom: 5, left: 0 }}>
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis yAxisId="left" tick={{ fontSize: 12 }} />
                  <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 12 }} />
                  <CartesianGrid strokeDasharray="3 3" />
                  <Tooltip />
                  <Legend />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="bodyweight"
                    name="Bodyweight (kg)"
                    stroke="#8884d8"
                    dot={false}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="calories"
                    name="Calories"
                    stroke="#82ca9d"
                    dot={false}
                  />
                  {showAverage && (
                    <>
                      <Line
                        yAxisId="left"
                        type="monotone"
                        dataKey="bodyweight_avg"
                        name="Bodyweight 7‑day Avg"
                        stroke="#8884d8"
                        strokeDasharray="3 3"
                        dot={false}
                      />
                      <Line
                        yAxisId="right"
                        type="monotone"
                        dataKey="calories_avg"
                        name="Calories 7‑day Avg"
                        stroke="#82ca9d"
                        strokeDasharray="3 3"
                        dot={false}
                      />
                    </>
                  )}
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      )}
    </div>
  );
}