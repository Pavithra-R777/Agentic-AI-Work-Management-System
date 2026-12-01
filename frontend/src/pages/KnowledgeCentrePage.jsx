import { useEffect, useState } from 'react'
import {
  BrainCircuit,
  FileText,
  Search,
  Sparkles,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react'
import { apiRequest } from '../api/client'

export default function KnowledgeCentrePage() {
  const [summary, setSummary] = useState(null)
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [processingId, setProcessingId] = useState(null)\n  const [uploading, setUploading] = useState(false)\n  const [selectedFile, setSelectedFile] = useState(null)
  const [processMsg, setProcessMsg] = useState('')

  const [query, setQuery] = useState('')
  const [selectedDocId, setSelectedDocId] = useState('')
  const [topK, setTopK] = useState(5)
  const [searching, setSearching] = useState(false)
  const [asking, setAsking] = useState(false)
  const [chunks, setChunks] = useState([])
  const [ragAnswer, setRagAnswer] = useState(null)\n  const [llmStatus, setLlmStatus] = useState(null)

  async function loadKnowledge() {
    setLoading(true)
    setError('')
    try {
      const [sumRes, docsRes, llmRes] = await Promise.all([
        apiRequest('/knowledge-centre/summary').catch(() => null),
        apiRequest('/knowledge-centre/documents').catch(() => []),
        apiRequest('/agents/rag-llm/status').catch(() => null),
      ])
      setSummary(sumRes)
      setDocuments(Array.isArray(docsRes) ? docsRes : docsRes?.documents || [])
    } catch (err) {
      setError(err.message || 'Failed to load Knowledge Centre')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadKnowledge()
  }, [])

  async function handleUpload(e) {
    e.preventDefault()
    if (!selectedFile) return

    setUploading(true)
    setError('')
    setProcessMsg('')

    try {
      const formData = new FormData()
      formData.append('file', selectedFile)

      const response = await fetch(
        `${import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'}/agents/rag/upload`,
        { method: 'POST', body: formData }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Document upload failed')
      }

      setProcessMsg(
        `Uploaded ${data.filename}. Click "Process RAG" to index it.`
      )
      setSelectedFile(null)
      e.target.reset()
      await loadKnowledge()
    } catch (err) {
      setError(err.message || 'Document upload failed')
    } finally {
      setUploading(false)
    }
  }

  async function handleProcessDoc(docId) {
    setProcessingId(docId)
    setError('')
    setProcessMsg('')
    try {
      const res = await apiRequest(`/agents/rag/process/${docId}`, { method: 'POST' })
      setProcessMsg(res?.message || `Document #${docId} processed into vector chunks.`)
      await loadKnowledge()
    } catch (err) {
      setError(err.message || 'Failed to process document')
    } finally {
      setProcessingId(null)
    }
  }

  async function handleRetrieve(e) {
    e.preventDefault()
    if (!query.trim()) return
    setSearching(true)
    setError('')
    setChunks([])
    try {
      const params = new URLSearchParams({
        query: query.trim(),
        top_k: String(topK || 5),
      })
      if (selectedDocId) params.set('document_id', selectedDocId)
      const res = await apiRequest(`/agents/rag/retrieve?${params.toString()}`)
      const list = Array.isArray(res) ? res : res?.results || res?.chunks || []
      setChunks(list)
    } catch (err) {
      setError(err.message || 'Semantic retrieval failed')
    } finally {
      setSearching(false)
    }
  }

  async function handleAskRagLlm() {
    if (!query.trim()) return
    setAsking(true)
    setError('')
    setRagAnswer(null)
    try {
      const res = await apiRequest('/agents/rag-llm/query', {
        method: 'POST',
        body: JSON.stringify({
          query: query.trim(),
          document_id: selectedDocId ? Number(selectedDocId) : null,
          top_k: Number(topK) || 5,
        }),
      })
      setRagAnswer(res)
    } catch (err) {
      setError(err.message || 'RAG + LLM query failed')
    } finally {
      setAsking(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Knowledge Centre & RAG</h1>
          <p className="text-sm text-slate-400 mt-1">
            Upload documents, index them with pgvector, and ask grounded questions using a local LLM
          </p>
        </div>
        <button
          onClick={loadKnowledge}
          disabled={loading}
          className="flex items-center gap-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm px-4 py-2.5 rounded-lg"
        >
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      {processMsg && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-sm">
          <CheckCircle2 size={17} />
          <span>{processMsg}</span>
        </div>
      )}

      <form
        onSubmit={handleUpload}
        className="bg-[#0c1424] border border-cyan-500/20 rounded-xl p-5"
      >
        <div className="flex flex-col md:flex-row md:items-end gap-3">
          <div className="flex-1">
            <label className="block text-xs text-slate-400 mb-1.5">
              Add Knowledge Document
            </label>
            <input
              type="file"
              accept=".txt,.md,.pdf,.docx"
              onChange={e => setSelectedFile(e.target.files?.[0] || null)}
              className="w-full text-sm text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-800 file:px-3 file:py-2 file:text-xs file:text-slate-200"
            />
            <p className="text-[11px] text-slate-500 mt-1.5">
              Supported: TXT, MD, PDF, DOCX · Maximum 10 MB
            </p>
          </div>
          <button
            type="submit"
            disabled={uploading || !selectedFile}
            className="bg-violet-500 hover:bg-violet-400 text-white font-semibold text-sm px-4 py-2.5 rounded-lg disabled:opacity-50"
          >
            {uploading ? 'Uploading...' : 'Upload Document'}
          </button>
        </div>
      </form>

      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-4">
            <p className="text-xs text-slate-400">Documents</p>
            <p className="text-2xl font-bold mt-2">
              {summary.total_documents ?? documents.length}
            </p>
          </div>
          <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-4">
            <p className="text-xs text-slate-400">Indexed Chunks</p>
            <p className="text-2xl font-bold mt-2">
              {summary.total_chunks ?? summary.indexed_chunks ?? 0}
            </p>
          </div>
          <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-4">
            <p className="text-xs text-slate-400">RAG Status</p>
            <p className="text-sm font-semibold text-cyan-400 mt-3">
              {summary.rag_status || 'Active'}
            </p>
          </div>
          <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-4">
            <p className="text-xs text-slate-400">Local LLM</p>
            <p className={`text-sm font-semibold mt-3 ${llmStatus?.model_installed ? 'text-emerald-400' : 'text-amber-400'}`}>
              {llmStatus?.model_installed
                ? `Ready · ${llmStatus.configured_model}`
                : 'Ollama/model not ready'}
            </p>
          </div>
        </div>
      )}

      {/* Query Box */}
      <form
        onSubmit={handleRetrieve}
        className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-4"
      >
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2">
            <label className="block text-xs text-slate-400 mb-1.5">Search or Ask Question</label>
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              placeholder="e.g., What is the leave policy or deployment checklist?"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Document Filter</label>
            <select
              value={selectedDocId}
              onChange={e => setSelectedDocId(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            >
              <option value="">All Documents</option>
              {documents.map(doc => (
                <option key={doc.id} value={doc.id}>
                  {doc.title || doc.filename || `Doc #${doc.id}`}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Top K</label>
            <input
              type="number"
              min="1"
              max="20"
              value={topK}
              onChange={e => setTopK(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="submit"
            disabled={searching || !query.trim()}
            className="flex items-center gap-2 bg-slate-800 hover:bg-slate-700 text-white text-sm px-4 py-2 rounded-lg disabled:opacity-50"
          >
            <Search size={15} /> {searching ? 'Retrieving...' : 'Retrieve Chunks'}
          </button>

          <button
            type="button"
            onClick={handleAskRagLlm}
            disabled={asking || !query.trim()}
            className="flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2 rounded-lg disabled:opacity-50"
          >
            <Sparkles size={15} /> {asking ? 'Generating...' : 'Ask RAG + LLM'}
          </button>
        </div>
      </form>

      {ragAnswer && (
        <div className="bg-[#0c1424] border border-cyan-500/30 rounded-xl p-5 space-y-3">
          <div className="flex items-center gap-2 text-cyan-400 text-sm font-semibold">
            <BrainCircuit size={17} />
            <span>RAG + LLM Answer</span>
          </div>
          <p className="text-sm text-slate-200 whitespace-pre-wrap leading-relaxed">
            {ragAnswer.answer || ragAnswer.response || ragAnswer.generated_text || 'No answer returned.'}
          </p>
        </div>
      )}

      {chunks.length > 0 && (
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="font-semibold text-sm">Retrieved Chunks ({chunks.length})</h3>
          <div className="space-y-3">
            {chunks.map((c, idx) => (
              <div
                key={c.id || idx}
                className="p-3.5 rounded-lg bg-slate-900/70 border border-slate-800 text-sm"
              >
                <div className="flex justify-between text-xs text-slate-400 mb-1.5">
                  <span>Document #{c.document_id ?? '—'}</span>
                  {c.similarity !== undefined && (
                    <span className="text-cyan-400">
                      Similarity: {Number(c.similarity).toFixed(3)}
                    </span>
                  )}
                </div>
                <p className="text-slate-200 text-xs leading-relaxed">
                  {c.content || c.chunk_text || c.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Documents List */}
      <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
        <h3 className="font-semibold mb-4">Knowledge Documents ({documents.length})</h3>
        {documents.length === 0 ? (
          <p className="text-sm text-slate-400">
            No documents found in the Knowledge Centre yet.
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {documents.map(doc => (
              <div
                key={doc.id}
                className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex items-start justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <FileText size={16} className="text-cyan-400 shrink-0" />
                    <p className="text-sm font-medium text-white truncate">
                      {doc.title || doc.filename || `Document #${doc.id}`}
                    </p>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    {doc.category || doc.doc_type || 'Document'} · ID #{doc.id}
                  </p>
                </div>
                <button
                  onClick={() => handleProcessDoc(doc.id)}
                  disabled={processingId === doc.id}
                  className="shrink-0 text-xs px-3 py-1.5 rounded-lg bg-violet-500/15 text-violet-300 hover:bg-violet-500/25 disabled:opacity-50"
                >
                  {processingId === doc.id ? 'Processing...' : 'Process RAG'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
