import React, { useEffect, useState } from 'react';
import { getVolume, getOneRmTimeline, getBwCaloriesOverlay } from '../api/client';

interface SummaryCard {
  title: string;
  value: string;
}

/**
 * Dashboard page showing high‑level metrics for the last week.
 *
 * Fetches volume, one‑rep‑max timeline and bodyweight/calorie overlays and
 * summarises them into simple cards.  In a real application you might
 * compute separate summaries for 28‑day ranges and multiple exercises.
 */
export default function Dashboard() {
  const [cards, setCards] = useState<SummaryCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const now = new Date();
        const from7 = new Date(now);
        from7.setDate(now.getDate() - 7);
        const from7Str = from7.toISOString().substring(0, 10);

        // Weekly volume for last 7 days
        const volumes: any[] = await getVolume({ group_by: 'week', from: from7Str });
        const totalVolume = volumes.reduce((sum: number, v: any) => sum + (v.volume ?? 0), 0);

        // Best estimated 1RM over last 7 days for exercise ID 1
        let best1Rm: string = 'N/A';
        try {
          const timeline: any[] = await getOneRmTimeline(1, { from: from7Str });
          if (timeline.length > 0) {
            const maxVal = timeline.reduce((max: number, item: any) => (item.value > max ? item.value : max), 0);
            best1Rm = maxVal.toFixed(1);
          }
        } catch {
          // ignore if endpoint unavailable
        }

        // Average bodyweight and calories over last 7 days
        let avgBw = 'N/A';
        let avgCal = 'N/A';
        try {
          const overlay: any[] = await getBwCaloriesOverlay({ from: from7Str });
          if (overlay.length > 0) {
            const bwSum = overlay.reduce((sum: number, item: any) => sum + (item.bodyweight_kg ?? 0), 0);
            const calSum = overlay.reduce((sum: number, item: any) => sum + (item.calories ?? 0), 0);
            avgBw = (bwSum / overlay.length).toFixed(1);
            avgCal = Math.round(calSum / overlay.length).toString();
          }
        } catch {
          // ignore
        }

        setCards([
          { title: 'Weekly Volume (last 7 days)', value: totalVolume.toFixed(0) },
          { title: 'Best Est. 1RM (Exercise 1)', value: best1Rm },
          { title: 'Avg Bodyweight (kg)', value: avgBw },
          { title: 'Avg Calories', value: avgCal },
        ]);
      } catch (err: any) {
        setError(err.message ?? 'Failed to load dashboard');
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  return (
    <div className="p-4 space-y-6">
      <h1 className="text-2xl font-semibold mb-4">Dashboard</h1>
      {loading ? (
        <p className="text-gray-600">Loading...</p>
      ) : error ? (
        <div className="text-red-600">{error}</div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {cards.map((card) => (
            <div key={card.title} className="bg-white shadow rounded p-4">
              <div className="text-sm text-gray-500 mb-1">{card.title}</div>
              <div className="text-3xl font-bold">{card.value}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}