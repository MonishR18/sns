import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,
});

export const api = {
  getCatalog: () => client.get('/catalog'),
  getProfiles: () => client.get('/profiles'),
  generateNetwork: (params) => client.post('/network/generate', params),
  runSimulation: (params) => client.post('/simulations/run', params),
  getInsights: (data) => client.post('/insights', data),
  getCategoryAgeMatrix: (params) => client.get('/analytics/category-age-matrix', { params }),
  getSyllabus: () => client.get('/syllabus'),
  exportRunUrl: (runId, format = 'json') => `${BASE_URL}/runs/${runId}/export?format=${format}`,
  healthCheck: () => client.get('/health'),
};

export default client;
