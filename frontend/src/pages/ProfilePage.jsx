import React, { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { authService } from '../services/auth'
import { User, Mail, Briefcase, Building2, Phone, FileText, Save } from 'lucide-react'
import toast from 'react-hot-toast'

export default function ProfilePage() {
  const { user, login } = useAuth()
  const [form, setForm] = useState({
    name: '',
    email: '',
    job_title: '',
    department: '',
    phone: '',
    bio: '',
  })
  const [loading, setLoading] = useState(false)
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (user) {
      setForm({
        name: user.name || '',
        email: user.email || '',
        job_title: user.job_title || '',
        department: user.department || '',
        phone: user.phone || '',
        bio: user.bio || '',
      })
    }
  }, [user])

  const setField = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }))
  }

  const startEditing = () => {
    setEditing(true)
  }

  const cancelEditing = () => {
    if (user) {
      setForm({
        name: user.name || '',
        email: user.email || '',
        job_title: user.job_title || '',
        department: user.department || '',
        phone: user.phone || '',
        bio: user.bio || '',
      })
    }
    setEditing(false)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!form.name.trim()) {
      return setError('Name is required')
    }

    setLoading(true)
    try {
      const updatedUser = await authService.updateProfile({
        name: form.name,
        job_title: form.job_title || null,
        department: form.department || null,
        phone: form.phone || null,
        bio: form.bio || null,
      })
      login(localStorage.getItem('token'), updatedUser)
      setEditing(false)
      setForm({
        name: updatedUser.name || '',
        email: updatedUser.email || '',
        job_title: updatedUser.job_title || '',
        department: updatedUser.department || '',
        phone: updatedUser.phone || '',
        bio: updatedUser.bio || '',
      })
      toast.success('Profile updated successfully')
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update profile')
    } finally {
      setLoading(false)
    }
  }

  if (!user) {
    return (
      <div className="flex items-center justify-center h-full p-6">
        <div className="rounded-3xl border border-gray-800 bg-gray-950/90 p-8 text-center text-gray-300">
          <p className="text-lg font-semibold">Unable to load profile</p>
          <p className="mt-2 text-sm text-gray-500">Please refresh the page or sign in again.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-y-auto px-8 py-8">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="rounded-3xl border border-gray-800 bg-gray-900/80 p-8 shadow-xl shadow-black/20">
          <div className="flex items-center justify-between gap-4 mb-6">
            <div className="flex items-center gap-4">
              <div className="flex h-14 w-14 items-center justify-center rounded-3xl bg-primary-600/20 text-primary-300">
                <User className="h-6 w-6" />
              </div>
              <div>
                <h1 className="text-2xl font-semibold text-white">Profile</h1>
                <p className="text-sm text-gray-400">View your current details, then click edit to update them.</p>
              </div>
            </div>
            {!editing ? (
              <button
                type="button"
                onClick={startEditing}
                className="btn-primary px-4 py-2 text-sm"
              >
                Edit Profile
              </button>
            ) : (
              <button
                type="button"
                onClick={cancelEditing}
                className="rounded-2xl border border-gray-700 px-4 py-2 text-sm text-gray-200 hover:bg-gray-800 transition-colors"
              >
                Cancel
              </button>
            )}
          </div>

          {!editing ? (
            <div className="space-y-5">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <ProfileField label="Full Name" value={form.name} />
                <ProfileField label="Email" value={form.email} />
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <ProfileField label="Job Title" value={form.job_title || 'Not set'} />
                <ProfileField label="Department" value={form.department || 'Not set'} />
              </div>
              <ProfileField label="Phone" value={form.phone || 'Not set'} />
              <ProfileField label="Short Bio" value={form.bio || 'No bio provided'} multiline />
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-5">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Full Name</label>
                  <div className="relative">
                    <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                    <input
                      type="text"
                      value={form.name}
                      onChange={setField('name')}
                      placeholder="Jane Smith"
                      className="input-field pl-10"
                      required
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Email</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                    <input
                      type="email"
                      value={form.email}
                      disabled
                      className="input-field pl-10 bg-gray-800/80 text-gray-400 cursor-not-allowed"
                    />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Job Title</label>
                  <div className="relative">
                    <Briefcase className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                    <input
                      type="text"
                      value={form.job_title}
                      onChange={setField('job_title')}
                      placeholder="Software Engineer"
                      className="input-field pl-10"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Department</label>
                  <div className="relative">
                    <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                    <input
                      type="text"
                      value={form.department}
                      onChange={setField('department')}
                      placeholder="Engineering"
                      className="input-field pl-10"
                    />
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Phone</label>
                <div className="relative">
                  <Phone className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                  <input
                    type="tel"
                    value={form.phone}
                    onChange={setField('phone')}
                    placeholder="+1 555 000 0000"
                    className="input-field pl-10"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Short Bio</label>
                <div className="relative">
                  <FileText className="absolute left-3 top-3 h-4 w-4 text-gray-500" />
                  <textarea
                    value={form.bio}
                    onChange={setField('bio')}
                    rows={4}
                    placeholder="A few words about yourself..."
                    className="input-field pl-10 resize-none"
                  />
                </div>
              </div>

              {error && (
                <div className="rounded-2xl border border-red-700/60 bg-red-900/20 px-4 py-3 text-sm text-red-300">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="btn-primary inline-flex items-center justify-center gap-2 w-full py-3"
              >
                <Save className="h-4 w-4" />
                {loading ? 'Updating...' : 'Save Changes'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}

function ProfileField({ label, value, multiline = false }) {
  return (
    <div className="rounded-3xl border border-gray-800 bg-gray-950/70 p-4">
      <p className="text-xs uppercase tracking-[0.18em] text-gray-500 mb-2">{label}</p>
      {multiline ? (
        <p className="whitespace-pre-line text-sm text-gray-100">{value}</p>
      ) : (
        <p className="text-sm text-gray-100">{value}</p>
      )}
    </div>
  )
}
