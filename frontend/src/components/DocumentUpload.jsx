import React, { useState, useRef } from 'react'
import { Upload, FileText, X, CheckCircle, AlertCircle, Loader, ShieldAlert, ShieldCheck } from 'lucide-react'
import { documentService } from '../services/documents'
import toast from 'react-hot-toast'

const ALLOWED_TYPES = {
  'application/pdf': 'PDF',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'DOCX',
  'application/msword': 'DOC',
  'text/plain': 'TXT',
  'image/png': 'PNG',
  'image/jpeg': 'JPG',
  'image/gif': 'GIF',
  'image/bmp': 'BMP',
  'image/webp': 'WEBP',
  'image/tiff': 'TIFF',
}

// ── Sensitive data warning modal ───────────────────────────────────────────────
function SensitiveDataModal({ findings, onRedactAndUpload, onCancel }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="bg-gray-900 border border-red-500/40 rounded-2xl w-full max-w-2xl shadow-2xl">
        {/* Header */}
        <div className="flex items-center gap-3 p-5 border-b border-gray-800">
          <div className="w-10 h-10 bg-red-500/20 rounded-lg flex items-center justify-center flex-shrink-0">
            <ShieldAlert className="h-5 w-5 text-red-400" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-white">Sensitive Data Detected</h2>
            <p className="text-xs text-gray-400 mt-0.5">
              {findings.length} potential secret{findings.length !== 1 ? 's' : ''} found in this document
            </p>
          </div>
        </div>

        {/* Findings list */}
        <div className="p-5 max-h-72 overflow-y-auto space-y-2">
          {findings.map((f, i) => (
            <div key={i} className="bg-gray-800 border border-gray-700 rounded-lg p-3">
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="text-xs font-semibold text-red-400 uppercase tracking-wide">{f.type}</span>
                <span className="text-xs text-gray-500">Line {f.line}</span>
              </div>
              <p className="text-xs font-mono text-yellow-300 mb-1">{f.masked_value}</p>
              <p className="text-xs text-gray-500 truncate">{f.line_preview}</p>
            </div>
          ))}
        </div>

        {/* Actions */}
        <div className="p-5 border-t border-gray-800 space-y-3">
          <p className="text-xs text-gray-400">
            Choose how to proceed. <span className="text-yellow-400 font-medium">Redact & Upload</span> replaces
            all detected secrets with <code className="bg-gray-800 px-1 rounded">[REDACTED]</code> before indexing.
          </p>
          <div className="flex gap-3">
            <button
              onClick={onCancel}
              className="flex-1 px-4 py-2.5 rounded-lg border border-gray-700 text-sm text-gray-300 hover:bg-gray-800 transition-colors"
            >
              Cancel Upload
            </button>
            <button
              onClick={onRedactAndUpload}
              className="flex-1 px-4 py-2.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-black font-semibold text-sm transition-colors flex items-center justify-center gap-2"
            >
              <ShieldCheck className="h-4 w-4" />
              Redact &amp; Upload
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

// ── Main component ─────────────────────────────────────────────────────────────
export default function DocumentUpload({ projectId, onUploaded }) {
  const [dragging, setDragging] = useState(false)
  const [file, setFile] = useState(null)
  const [progress, setProgress] = useState(0)
  // idle | scanning | sensitive | uploading | success | error
  const [status, setStatus] = useState('idle')
  const [errorMsg, setErrorMsg] = useState('')
  const [findings, setFindings] = useState([])
  const inputRef = useRef()

  const handleFile = (f) => {
    if (!ALLOWED_TYPES[f.type]) {
      toast.error('Only PDF, DOCX, TXT, and image files are supported')
      return
    }
    setFile(f)
    setStatus('idle')
    setErrorMsg('')
    setFindings([])
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files[0]
    if (f) handleFile(f)
  }

  // Step 1: scan for sensitive data
  const handleScanAndUpload = async () => {
    if (!file) return
    setStatus('scanning')
    setProgress(0)
    try {
      const result = await documentService.scan(projectId, file)
      if (result.has_sensitive_data) {
        setFindings(result.findings)
        setStatus('sensitive')
      } else {
        // Clean — proceed directly
        await doUpload(false)
      }
    } catch (err) {
      setStatus('error')
      setErrorMsg(err.response?.data?.detail || 'Scan failed')
      toast.error('Document scan failed')
    }
  }

  // Step 2: actual upload
  const doUpload = async (redact) => {
    setStatus('uploading')
    setProgress(0)
    try {
      const doc = await documentService.upload(projectId, file, setProgress, redact)
      setStatus('success')
      const msg = redact
        ? `"${doc.filename}" uploaded with sensitive data redacted (${doc.chunk_count} chunks)`
        : `"${doc.filename}" uploaded and indexed (${doc.chunk_count} chunks)`
      toast.success(msg)
      onUploaded(doc)
      setTimeout(() => {
        setFile(null)
        setStatus('idle')
        setProgress(0)
        setFindings([])
      }, 2000)
    } catch (err) {
      setStatus('error')
      setErrorMsg(err.response?.data?.detail || 'Upload failed')
      toast.error('Upload failed')
    }
  }

  const handleCancelSensitive = () => {
    setFile(null)
    setStatus('idle')
    setFindings([])
  }

  const formatSize = (bytes) => {
    if (!bytes) return ''
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  const isScanning = status === 'scanning'
  const isUploading = status === 'uploading'
  const isBusy = isScanning || isUploading

  return (
    <>
      {/* Sensitive data modal */}
      {status === 'sensitive' && (
        <SensitiveDataModal
          findings={findings}
          onRedactAndUpload={() => doUpload(true)}
          onCancel={handleCancelSensitive}
        />
      )}

      <div className="space-y-4">
        {/* Drop zone */}
        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => !isBusy && inputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 ${
            isBusy ? 'cursor-not-allowed opacity-60' : 'cursor-pointer'
          } ${
            dragging
              ? 'border-primary-500 bg-primary-600/10'
              : 'border-gray-700 hover:border-gray-600 hover:bg-gray-800/50'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,.doc,.txt,.png,.jpg,.jpeg,.gif,.bmp,.webp,.tiff,.tif"
            className="hidden"
            onChange={(e) => e.target.files[0] && handleFile(e.target.files[0])}
          />
          <Upload className="h-8 w-8 text-gray-500 mx-auto mb-3" />
          <p className="text-sm font-medium text-gray-300">Drop a file here or click to browse</p>
          <p className="text-xs text-gray-500 mt-1">PDF, DOCX, TXT, PNG, JPG, GIF, BMP, WEBP — up to 50MB</p>
        </div>

        {/* Selected file card */}
        {file && (
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-primary-600/20 rounded-lg flex items-center justify-center flex-shrink-0">
                <FileText className="h-5 w-5 text-primary-400" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-200 truncate">{file.name}</p>
                <p className="text-xs text-gray-500">{formatSize(file.size)}</p>
              </div>
              {status === 'idle' && (
                <button onClick={() => setFile(null)} className="text-gray-500 hover:text-gray-300">
                  <X className="h-4 w-4" />
                </button>
              )}
              {status === 'success' && <CheckCircle className="h-5 w-5 text-green-400" />}
              {status === 'error' && <AlertCircle className="h-5 w-5 text-red-400" />}
              {isBusy && <Loader className="h-5 w-5 text-primary-400 animate-spin" />}
            </div>

            {/* Progress bar */}
            {isBusy && (
              <div className="mt-3">
                <div className="flex justify-between text-xs text-gray-500 mb-1">
                  <span>{isScanning ? 'Scanning for sensitive data...' : 'Processing...'}</span>
                  {isUploading && <span>{progress}%</span>}
                </div>
                <div className="h-1.5 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${
                      isScanning ? 'bg-yellow-500 w-full animate-pulse' : 'bg-primary-500'
                    }`}
                    style={isUploading ? { width: `${progress}%` } : {}}
                  />
                </div>
              </div>
            )}

            {status === 'error' && (
              <p className="mt-2 text-xs text-red-400">{errorMsg}</p>
            )}

            {status === 'idle' && (
              <button onClick={handleScanAndUpload} className="btn-primary w-full mt-3 text-sm">
                Upload & Index Document
              </button>
            )}
          </div>
        )}
      </div>
    </>
  )
}
