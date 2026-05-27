import api from './api'

export const documentService = {
  list: async (projectId) => {
    const { data } = await api.get(`/projects/${projectId}/documents`)
    return data
  },

  // Step 1: scan file for sensitive data before uploading
  scan: async (projectId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await api.post(`/projects/${projectId}/scan`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data // { findings, has_sensitive_data, temp_path, filename }
  },

  // Step 2: upload (with optional redact flag)
  upload: async (projectId, file, onProgress, redact = false) => {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await api.post(
      `/projects/${projectId}/upload?redact=${redact}`,
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => {
          if (onProgress && e.total) {
            onProgress(Math.round((e.loaded * 100) / e.total))
          }
        },
      }
    )
    return data
  },
}
