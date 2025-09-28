import React, { useEffect, useState, useRef } from 'react';
import { createWorkout, getWorkouts } from '../api/client';
import { Button } from '../components/ui/button';
import {
  Select,
  SelectTrigger,
  SelectContent,
  SelectItem,
  SelectValue,
} from '@shadcn/ui/select';

interface SetRow {
  exercise: string;
  weight: string;
  reps: string;
  rpe: string;
  notes: string;
}

/**
 * Log page for quickly entering workout sets.
 *
 * Provides a table where each row represents a single set.  Users can
 * select an exercise, enter the weight, reps, optional RPE and notes.
 * Additional rows can be added with the Add Set button or by pressing
 * Enter in the last input.  On save, each row is posted to the
 * `/workouts` endpoint as a single‑set workout entry.  This page uses
 * accessible form controls from shadcn/ui and supports keyboard
 * navigation (arrow up/down, Tab, Enter).
 */
export default function Log() {
  const [rows, setRows] = useState<SetRow[]>([
    { exercise: '', weight: '', reps: '', rpe: '', notes: '' },
  ]);
  const [exercises, setExercises] = useState<string[]>([]);
  const [loadingExercises, setLoadingExercises] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const tableRef = useRef<HTMLTableElement>(null);

  // Fetch list of exercises from existing workouts to populate the select.
  useEffect(() => {
    async function fetchExercises() {
      try {
        const workouts = await getWorkouts();
        const unique: Set<string> = new Set();
        workouts.forEach((w) => unique.add(w.exercise));
        setExercises(Array.from(unique));
      } catch {
        // ignore errors; leave exercises empty
      } finally {
        setLoadingExercises(false);
      }
    }
    fetchExercises();
  }, []);

  /**
   * Handle change of a cell in the row table.
   */
  const handleRowChange = (index: number, field: keyof SetRow, value: string) => {
    setRows((prev) => {
      const updated = [...prev];
      updated[index] = { ...updated[index], [field]: value };
      return updated;
    });
  };

  /**
   * Add a new empty row to the table and focus the first input.
   */
  const addRow = () => {
    setRows((prev) => [...prev, { exercise: '', weight: '', reps: '', rpe: '', notes: '' }]);
    // Focus will be handled in useEffect below when rows length changes
  };

  // Focus the first input in the last row when a new row is added
  useEffect(() => {
    if (!tableRef.current) return;
    const lastRow = tableRef.current.querySelector(
      `tbody tr:last-child input, tbody tr:last-child select`
    ) as HTMLElement | null;
    lastRow?.focus();
  }, [rows.length]);

  /**
   * Handle keyboard events on input fields to support row navigation and
   * adding a new row on Enter.
   */
  const handleKeyDown = (index: number, event: React.KeyboardEvent<HTMLInputElement | HTMLSelectElement>) => {
    const rowCount = rows.length;
    if (event.key === 'ArrowDown') {
      // Move to the same field in the next row if exists
      if (index < rowCount - 1) {
        event.preventDefault();
        const nextRowInputs = tableRef.current?.querySelectorAll<HTMLTableCellElement>(
          `tbody tr:nth-child(${index + 2}) input, tbody tr:nth-child(${index + 2}) select`
        );
        // Find the index of current cell within row to replicate focus position
        const currentRowInputs = tableRef.current?.querySelectorAll<HTMLTableCellElement>(
          `tbody tr:nth-child(${index + 1}) input, tbody tr:nth-child(${index + 1}) select`
        );
        if (nextRowInputs && currentRowInputs) {
          const targetIndex = Array.from(currentRowInputs).findIndex((el) => el === event.target);
          const nextEl = nextRowInputs[targetIndex] as HTMLElement | undefined;
          nextEl?.focus();
        }
      }
    } else if (event.key === 'ArrowUp') {
      // Move to the same field in the previous row if exists
      if (index > 0) {
        event.preventDefault();
        const prevRowInputs = tableRef.current?.querySelectorAll<HTMLTableCellElement>(
          `tbody tr:nth-child(${index}) input, tbody tr:nth-child(${index}) select`
        );
        const currentRowInputs = tableRef.current?.querySelectorAll<HTMLTableCellElement>(
          `tbody tr:nth-child(${index + 1}) input, tbody tr:nth-child(${index + 1}) select`
        );
        if (prevRowInputs && currentRowInputs) {
          const targetIndex = Array.from(currentRowInputs).findIndex((el) => el === event.target);
          const prevEl = prevRowInputs[targetIndex] as HTMLElement | undefined;
          prevEl?.focus();
        }
      }
    } else if (event.key === 'Enter') {
      // Add new row when pressing Enter on last row's last field
      const isLastRow = index === rowCount - 1;
      const parentRow = (event.target as HTMLElement).closest('tr');
      const isLastField = parentRow
        ? Array.from(parentRow.querySelectorAll('input, select')).pop() === event.target
        : false;
      if (isLastRow && isLastField) {
        event.preventDefault();
        addRow();
      }
    }
  };

  /**
   * Save all rows as separate workout entries.
   */
  const handleSave = async () => {
    setSaving(true);
    setMessage(null);
    try {
      const dateStr = new Date().toISOString().substring(0, 10);
      await Promise.all(
        rows
          .filter((r) => r.exercise && r.weight && r.reps)
          .map((r) =>
            createWorkout({
              date: dateStr,
              exercise: r.exercise,
              sets: 1,
              reps: parseFloat(r.reps),
              weight: parseFloat(r.weight),
              rpe: r.rpe ? parseFloat(r.rpe) : undefined,
              notes: r.notes || undefined,
            })
          )
      );
      setMessage('Workout saved!');
      // Reset rows to a single empty row
      setRows([{ exercise: '', weight: '', reps: '', rpe: '', notes: '' }]);
    } catch (err: any) {
      setMessage(err?.message ?? 'Failed to save');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-4 space-y-4" aria-label="Log page">
      <h1 className="text-2xl font-semibold">Log Workout</h1>
      <p className="text-gray-600 text-sm">
        Select a program template (optional) and log your sets.  Use the keyboard to navigate
        rows (↑ ↓ arrows) and press Enter at the end of a row to add another.
      </p>
      {/* Template selection placeholder */}
      <div className="mb-4">
        <label htmlFor="template" className="block text-sm font-medium text-gray-700 mb-1">
          Program Template
        </label>
        <select
          id="template"
          name="template"
          className="w-full border border-gray-300 rounded p-2"
          onChange={() => {}}
        >
          <option value="">-- None --</option>
          <option value="push">Push Day</option>
          <option value="pull">Pull Day</option>
          <option value="legs">Leg Day</option>
        </select>
      </div>
      <div className="overflow-x-auto">
        <table
          ref={tableRef}
          className="min-w-full text-sm border border-gray-200 rounded"
        >
          <thead>
            <tr className="bg-gray-100">
              <th className="px-3 py-2 text-left">Exercise</th>
              <th className="px-3 py-2 text-left">Weight</th>
              <th className="px-3 py-2 text-left">Reps</th>
              <th className="px-3 py-2 text-left">RPE</th>
              <th className="px-3 py-2 text-left">Notes</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, idx) => (
              <tr key={idx}>
                <td className="border-t border-gray-200 px-2 py-1">
                  {loadingExercises ? (
                    <input
                      type="text"
                      value={row.exercise}
                      onChange={(e) => handleRowChange(idx, 'exercise', e.target.value)}
                      onKeyDown={(e) => handleKeyDown(idx, e)}
                      className="w-full border rounded p-1"
                      aria-label="Exercise"
                    />
                  ) : (
                    <select
                      value={row.exercise}
                      onChange={(e) => handleRowChange(idx, 'exercise', e.target.value)}
                      onKeyDown={(e) => handleKeyDown(idx, e)}
                      className="w-full border rounded p-1"
                      aria-label="Exercise"
                    >
                      <option value="">Select exercise</option>
                      {exercises.map((ex) => (
                        <option key={ex} value={ex}>
                          {ex}
                        </option>
                      ))}
                    </select>
                  )}
                </td>
                <td className="border-t border-gray-200 px-2 py-1">
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={row.weight}
                    onChange={(e) => handleRowChange(idx, 'weight', e.target.value)}
                    onKeyDown={(e) => handleKeyDown(idx, e)}
                    className="w-full border rounded p-1"
                    aria-label="Weight"
                  />
                </td>
                <td className="border-t border-gray-200 px-2 py-1">
                  <input
                    type="number"
                    min="0"
                    step="0.5"
                    value={row.reps}
                    onChange={(e) => handleRowChange(idx, 'reps', e.target.value)}
                    onKeyDown={(e) => handleKeyDown(idx, e)}
                    className="w-full border rounded p-1"
                    aria-label="Reps"
                  />
                </td>
                <td className="border-t border-gray-200 px-2 py-1">
                  <input
                    type="number"
                    min="0"
                    max="10"
                    step="0.5"
                    value={row.rpe}
                    onChange={(e) => handleRowChange(idx, 'rpe', e.target.value)}
                    onKeyDown={(e) => handleKeyDown(idx, e)}
                    className="w-full border rounded p-1"
                    aria-label="RPE"
                  />
                </td>
                <td className="border-t border-gray-200 px-2 py-1">
                  <input
                    type="text"
                    value={row.notes}
                    onChange={(e) => handleRowChange(idx, 'notes', e.target.value)}
                    onKeyDown={(e) => handleKeyDown(idx, e)}
                    className="w-full border rounded p-1"
                    aria-label="Notes"
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex space-x-2 mt-4">
        <Button type="button" onClick={addRow} variant="outline">
          Add Set
        </Button>
        <Button type="button" onClick={handleSave} disabled={saving || rows.length === 0}>
          {saving ? 'Saving…' : 'Save Workout'}
        </Button>
      </div>
      {message && <div className="text-sm mt-2 text-blue-700">{message}</div>}
    </div>
  );
}