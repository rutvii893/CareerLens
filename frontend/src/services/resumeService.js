import api from './api';

export const resumeService = {
  uploadResume: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/resumes/upload', formData, {
      timeout: 90000,
    });
    return response.data;
  },
  getAnalysis: async (id) => {
    const response = await api.get(`/resumes/${id}/analysis`);
    return response.data;
  }
};
