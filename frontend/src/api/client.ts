/*
 * Simple typed API client generated from the FastAPI endpoints.
 * Each function returns a Promise resolving to the JSON response.
 */

const API_URL = import.meta.env.VITE_API_URL ?? '';

async function request<T>(url: string, options: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`HTTP ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export interface OneRmRequest {
  exercise_id: number;
  weight: number;
  reps: number;
  rpe?: number;
  formulas?: string[];
}

export async function estimateOneRm(data: OneRmRequest) {
  return request<any>(`${API_URL}/api/v1/estimates/one-rm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

export async function getOneRmTimeline(
  exerciseId: number,
  params?: { from?: string; to?: string }
) {
  const query = new URLSearchParams();
  query.set('exercise_id', String(exerciseId));
  if (params?.from) query.set('from', params.from);
  if (params?.to) query.set('to', params.to);
  return request<any>(`${API_URL}/api/v1/analytics/one-rm-timeline?${query.toString()}`, {
    method: 'GET',
  });
}

export async function getVolume(
  params?: { group_by?: string; exercise_id?: number; from?: string; to?: string }
) {
  const query = new URLSearchParams();
  if (params?.group_by) query.set('group_by', params.group_by);
  if (params?.exercise_id) query.set('exercise_id', String(params.exercise_id));
  if (params?.from) query.set('from', params.from);
  if (params?.to) query.set('to', params.to);
  return request<any>(`${API_URL}/api/v1/analytics/volume?${query.toString()}`, {
    method: 'GET',
  });
}

export async function getSetDistribution(
  params?: { exercise_id?: number; bins?: string; from?: string; to?: string }
) {
  const query = new URLSearchParams();
  if (params?.exercise_id) query.set('exercise_id', String(params.exercise_id));
  if (params?.bins) query.set('bins', params.bins);
  if (params?.from) query.set('from', params.from);
  if (params?.to) query.set('to', params.to);
  return request<any>(`${API_URL}/api/v1/analytics/set-distribution?${query.toString()}`, {
    method: 'GET',
  });
}

export async function getBwCaloriesOverlay(
  params?: { from?: string; to?: string; user_id?: number; smooth?: number }
) {
  const query = new URLSearchParams();
  if (params?.from) query.set('from', params.from);
  if (params?.to) query.set('to', params.to);
  if (params?.user_id) query.set('user_id', String(params.user_id));
  if (params?.smooth) query.set('smooth', String(params.smooth));
  return request<any>(`${API_URL}/api/v1/analytics/bw-calories-overlay?${query.toString()}`, {
    method: 'GET',
  });
}

// Workout interfaces and endpoints
export interface WorkoutCreate {
  date: string;
  exercise: string;
  sets: number;
  reps: number;
  weight: number;
  rpe?: number | null;
  notes?: string;
}

export interface WorkoutRead extends WorkoutCreate {
  id: number;
}

export async function getWorkouts() {
  return request<WorkoutRead[]>(`${API_URL}/api/v1/workouts`, { method: 'GET' });
}

export async function createWorkout(workout: WorkoutCreate) {
  return request<WorkoutRead>(`${API_URL}/api/v1/workouts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(workout),
  });
}