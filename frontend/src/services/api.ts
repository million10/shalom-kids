const API_ORIGIN = import.meta.env.VITE_API_URL || ''
const BASE = `${API_ORIGIN}/api/v1`

export function getAdminKey(): string {
  return localStorage.getItem('admin_key') || '';
}

export function setAdminKey(key: string) {
  localStorage.setItem('admin_key', key);
}

export function clearAdminKey() {
  localStorage.removeItem('admin_key');
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-Admin-Key': getAdminKey(),
      ...(options.headers || {}),
    },
  });
  if (res.status === 401) {
    clearAdminKey();
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  stats: () => request<Record<string, number>>('/admin/stats'),
  learners: () => request<LearnerRow[]>('/admin/learners'),
  subjects: () => request<SubjectRow[]>('/admin/subjects'),
  createSubject: (data: Partial<SubjectRow>) =>
    request<{ id: string }>('/admin/subjects', { method: 'POST', body: JSON.stringify(data) }),
  updateSubject: (id: string, data: Partial<SubjectRow>) =>
    request(`/admin/subjects/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteSubject: (id: string) =>
    request(`/admin/subjects/${id}`, { method: 'DELETE' }),
  lessons: () => request<LessonRow[]>('/admin/lessons'),
  createLesson: (data: Partial<LessonRow>) =>
    request<{ id: string }>('/admin/lessons', { method: 'POST', body: JSON.stringify(data) }),
  deleteLesson: (id: string) =>
    request(`/admin/lessons/${id}`, { method: 'DELETE' }),
  questions: () => request<QuestionRow[]>('/admin/questions'),
  createQuestion: (data: unknown) =>
    request<{ id: string }>('/admin/questions', { method: 'POST', body: JSON.stringify(data) }),
  deleteQuestion: (id: string) =>
    request(`/admin/questions/${id}`, { method: 'DELETE' }),
  stories: () => request<StoryRow[]>('/admin/stories'),
  createStory: (data: Record<string, unknown>) =>
    request<{ id: string }>('/admin/stories', { method: 'POST', body: JSON.stringify(data) }),
  deleteStory: (id: string) =>
    request(`/admin/stories/${id}`, { method: 'DELETE' }),
  achievements: () => request<AchievementRow[]>('/admin/achievements'),
  publicSubjects: () => request<PublicSubject[]>('/subjects'),
};

export interface SubjectRow {
  id: string; slug: string; name_en: string; name_am: string;
  icon: string; is_active: boolean;
}
export interface LessonRow {
  id: string; subject_id: string; title_en: string; title_am: string;
  difficulty: string; is_published: boolean; sort_order: number;
}
export interface QuestionRow {
  id: string; subject_id: string; type: string; question_en: string;
  difficulty: string; is_active: boolean; options_count: number;
}
export interface StoryRow {
  id: string; title_en: string; title_am: string;
  difficulty: string; is_published: boolean;
}
export interface AchievementRow {
  id: string; code: string; name_en: string; icon: string; stars_reward: number;
}
export interface LearnerRow {
  id: string; display_name: string; age_group: string; stars: number;
  level: number; quizzes_taken: number; lessons_completed: number;
}
export interface PublicSubject {
  id: string; slug: string; name_en: string; name_am: string; icon: string;
}
