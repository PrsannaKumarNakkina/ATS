import { useState, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Search, User, Mail, Phone, Upload, FileText, ExternalLink } from "lucide-react";
import { candidatesApi, type CandidateCreate } from "@/api/candidates";

const schema = z.object({
  first_name: z.string().min(1, "Required"),
  last_name: z.string().min(1, "Required"),
  email: z.string().email("Invalid email"),
  phone: z.string().optional(),
  linkedin_url: z.string().url("Invalid URL").optional().or(z.literal("")),
});

type FormValues = z.infer<typeof schema>;

export default function CandidatesPage() {
  const [showCreate, setShowCreate] = useState(false);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const csvRef = useRef<HTMLInputElement>(null);
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["candidates", page, search],
    queryFn: () => candidatesApi.list({ page, size: 20, search: search || undefined }),
  });

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormValues>({
    resolver: zodResolver(schema),
  });

  const createCandidate = useMutation({
    mutationFn: (data: CandidateCreate) => candidatesApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["candidates"] });
      setShowCreate(false);
      reset();
    },
  });

  const uploadResume = useMutation({
    mutationFn: ({ candidateId, file }: { candidateId: string; file: File }) =>
      candidatesApi.uploadDocument(candidateId, file, "RESUME"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["candidates"] }),
  });

  const importCsv = useMutation({
    mutationFn: (file: File) => candidatesApi.importCsv(file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["candidates"] });
    },
  });

  const onSubmit = (values: FormValues) => {
    createCandidate.mutate({
      ...values,
      phone: values.phone || undefined,
      linkedin_url: values.linkedin_url || undefined,
    });
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file && selectedId) {
      uploadResume.mutate({ candidateId: selectedId, file });
    }
    e.target.value = "";
  };

  const handleCsvChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) importCsv.mutate(file);
    e.target.value = "";
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">Candidates</h1>
          <p className="text-sm text-gray-500 mt-1">
            {data ? `${data.total} total` : ""}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => csvRef.current?.click()}
            className="flex items-center gap-2 border border-gray-200 text-gray-600 px-3 py-2 rounded-lg text-sm hover:border-gray-300 transition-colors"
          >
            <FileText size={14} />
            Import CSV
          </button>
          <button
            onClick={() => setShowCreate(true)}
            className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
          >
            <Plus size={16} />
            Add Candidate
          </button>
        </div>
      </div>

      {importCsv.isPending && (
        <div className="bg-indigo-50 border border-indigo-200 rounded-lg px-4 py-2 text-sm text-indigo-700 mb-4">
          CSV import queued — candidates will appear shortly.
        </div>
      )}

      {/* Search */}
      <div className="relative mb-6">
        <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
        <input
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          placeholder="Search by name or email…"
          className="w-full border border-gray-200 rounded-xl pl-9 pr-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      {isLoading ? (
        <div className="text-gray-400 text-sm">Loading…</div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-2">
            {data?.items.map((c) => (
              <div
                key={c.candidate_id}
                className="bg-white border border-gray-200 rounded-xl px-5 py-4 flex items-center gap-4 hover:border-indigo-200 hover:shadow-sm transition-all"
              >
                <div className="w-9 h-9 bg-indigo-50 rounded-full flex items-center justify-center text-indigo-600 text-sm font-semibold flex-shrink-0">
                  {c.first_name[0]}{c.last_name[0]}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-900">{c.first_name} {c.last_name}</p>
                  <div className="flex items-center gap-3 mt-0.5 text-xs text-gray-400">
                    <span className="flex items-center gap-1"><Mail size={10} />{c.email}</span>
                    {c.phone && <span className="flex items-center gap-1"><Phone size={10} />{c.phone}</span>}
                    {c.linkedin_url && (
                      <a href={c.linkedin_url} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}
                        className="flex items-center gap-1 text-indigo-400 hover:text-indigo-600">
                        <ExternalLink size={10} />LinkedIn
                      </a>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  {c.open_applications > 0 && (
                    <span className="text-xs text-gray-500">{c.open_applications} application{c.open_applications > 1 ? "s" : ""}</span>
                  )}
                  {c.resume_text && (
                    <span className="text-xs bg-green-50 text-green-600 px-2 py-0.5 rounded-full">Resume parsed</span>
                  )}
                  <button
                    onClick={() => { setSelectedId(c.candidate_id); fileRef.current?.click(); }}
                    className="text-xs text-gray-400 hover:text-indigo-500 flex items-center gap-1 transition-colors"
                  >
                    <Upload size={12} />
                    Resume
                  </button>
                </div>
              </div>
            ))}
            {data?.items.length === 0 && (
              <div className="text-center py-16 text-gray-400">
                <User size={32} className="mx-auto mb-3 opacity-40" />
                <p className="text-sm">No candidates found.</p>
              </div>
            )}
          </div>

          {/* Pagination */}
          {data && data.pages > 1 && (
            <div className="flex justify-center gap-2 mt-6">
              <button
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
                className="px-3 py-1 text-sm border border-gray-200 rounded-lg disabled:opacity-40 hover:border-indigo-300 transition-colors"
              >
                Previous
              </button>
              <span className="text-sm text-gray-500 self-center">
                {page} / {data.pages}
              </span>
              <button
                disabled={page >= data.pages}
                onClick={() => setPage(page + 1)}
                className="px-3 py-1 text-sm border border-gray-200 rounded-lg disabled:opacity-40 hover:border-indigo-300 transition-colors"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}

      {/* Hidden file inputs */}
      <input ref={fileRef} type="file" accept=".pdf" className="hidden" onChange={handleFileChange} />
      <input ref={csvRef} type="file" accept=".csv" className="hidden" onChange={handleCsvChange} />

      {/* Create Candidate Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md">
            <div className="p-5 border-b border-gray-100">
              <h2 className="font-semibold text-gray-900">Add Candidate</h2>
            </div>
            <form onSubmit={handleSubmit(onSubmit)} className="p-5 space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">First Name *</label>
                  <input {...register("first_name")} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
                  {errors.first_name && <p className="text-red-500 text-xs mt-1">{errors.first_name.message}</p>}
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Last Name *</label>
                  <input {...register("last_name")} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
                  {errors.last_name && <p className="text-red-500 text-xs mt-1">{errors.last_name.message}</p>}
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Email *</label>
                <input {...register("email")} type="email" className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
                {errors.email && <p className="text-red-500 text-xs mt-1">{errors.email.message}</p>}
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Phone</label>
                <input {...register("phone")} type="tel" className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">LinkedIn URL</label>
                <input {...register("linkedin_url")} type="url" placeholder="https://linkedin.com/in/…" className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
                {errors.linkedin_url && <p className="text-red-500 text-xs mt-1">{errors.linkedin_url.message}</p>}
              </div>

              {createCandidate.isError && (
                <p className="text-red-500 text-sm">Something went wrong. Please try again.</p>
              )}

              <div className="flex justify-end gap-3 pt-1">
                <button
                  type="button"
                  onClick={() => { setShowCreate(false); reset(); }}
                  className="text-sm text-gray-500 hover:text-gray-800 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting || createCandidate.isPending}
                  className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
                >
                  {createCandidate.isPending ? "Adding…" : "Add Candidate"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
