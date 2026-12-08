import api from './axios';

export const userApi = {
  updateProfile: (data) => api.put('/users/profile', data),
  changePassword: (data) => api.put('/users/password', data),
  setLearningGoal: (learning_goal) => api.put('/users/learning-goal', { learning_goal }),
  uploadAvatar: (formData) =>
    api.post('/users/avatar', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
  exportData: () => api.get('/users/export-data'),
  deleteAccount: (password) => api.delete('/users/account', { data: { password } })
};

export const topicApi = {
  getAll: () => api.get('/topics'),
  getById: (id) => api.get(`/topics/${id}`)
};

export const vocabApi = {
  getByTopic: (topicId, params) => api.get(`/vocabularies/topic/${topicId}`, { params }),
  getById: (id) => api.get(`/vocabularies/${id}`),
  markAsLearned: (id) => api.post(`/vocabularies/${id}/learn`),
  search: (q, params = {}) => api.get('/vocabularies/search', { params: { q, ...params } })
};

export const exerciseApi = {
  getVocabExercises: (topicId, count = 10, attemptId) => api.get(`/exercises/vocab/${topicId}`, { params: { count, attemptId } }),
  submitVocabExercises: (results, attempt_id) => api.post('/exercises/vocab/submit', { attempt_id, results })
};

export const reviewApi = {
  getDue: (limit = 30) => api.get('/reviews/due', { params: { limit } }),
  getLearning: (limit = 100) => api.get('/reviews/learning', { params: { limit } }),
  getUpcoming: (days = 7) => api.get('/reviews/upcoming', { params: { days } }),
  getStats: () => api.get('/reviews/stats'),
  answer: (vocabId, data) => api.post(`/reviews/${vocabId}/answer`, data),
  answerReview: (vocabId, data) => api.post(`/reviews/${vocabId}/answer`, data)
};

export const adminApi = {
  getUsers: (params) => api.get('/admin/users', { params }),
  updateRole: (id, role) => api.put(`/admin/users/${id}/role`, { role }),
  toggleStatus: (id) => api.put(`/admin/users/${id}/status`),
  createVocab: (data) => api.post('/admin/vocabularies', data),
  updateVocab: (id, data) => api.put(`/admin/vocabularies/${id}`, data),
  deleteVocab: (id) => api.delete(`/admin/vocabularies/${id}`),
  getAuditLogs: (params) => api.get('/admin/audit-logs', { params }),
  getAiFeedbacks: (params) => api.get('/admin/ai-feedback', { params }),
  getAiFeedbackImage: (id) => api.get(`/admin/ai-feedback/${id}/image`, { responseType: 'blob' }),
  reviewAiFeedback: (id, data) => api.patch(`/admin/ai-feedback/${id}/review`, data),
  deleteAiFeedback: (id) => api.delete(`/admin/ai-feedback/${id}`)
};

export const statsApi = {
  getOverview: () => api.get('/stats/overview'),
  getMyProgress: () => api.get('/stats/my-progress'),
  getLearningTrends: () => api.get('/stats/learning-trends')
};

export const vocabListApi = {
  getAll: () => api.get('/vocab-lists'),
  getById: (id) => api.get(`/vocab-lists/${id}`),
  create: (data) => api.post('/vocab-lists', data),
  update: (id, data) => api.put(`/vocab-lists/${id}`, data),
  delete: (id) => api.delete(`/vocab-lists/${id}`),
  syncWord: (data) => api.post('/vocab-lists/words/sync', data),
  removeWord: (listId, vocabId) => api.delete(`/vocab-lists/${listId}/words/${vocabId}`),
  getWordMembership: (params) => api.get('/vocab-lists/words/membership', { params })
};

export const aiApi = {
  health: () => api.get('/ai/health', { timeout: 5000 }),
  identify: (formData) =>
    api.post('/ai/identify', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 30000
    }),
  chat: (formData) =>
    api.post('/ai/chat', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 45000
    }),
  chatFeedback: (data) => api.post('/ai/chat-feedback', data),
  refineStatus: (jobId) => api.get(`/ai/refine/${jobId}`, { timeout: 5000 }),
  feedback: (data) => api.post('/ai/feedback', data)
};
