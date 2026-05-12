import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Briefcase, MapPin, Users, ChevronRight } from "lucide-react";
import { jobsApi, type JobCreate } from "@/api/jobs";

const STATUS_COLORS: Record<string, string> = {
  DRAFT: "bg-gray-100 text-gray-600",
  OPEN: "bg-green-100 text-green-700",
  CLOSED: "bg-red-100 text-red-600",
  ON_HOLD: "bg-yellow-100 text-yellow-700",
};

const schema = z.object({
  title: z.string().min(1, "Title is required"),
  description: z.string().min(1, "Description is required"),
  requirements: z.string().optional(),
  dept_id: z.string().min(1, "Select a department"),
  job_type_id: z.number().min(1, "Select a job type"),
  level_id: z.number().min(1, "Select a level"),
  location: z.string().optional(),
  headcount: z.number().min(1),
  pipeline_stage_type_ids: z.array(z.number()).min(1, "Select at least one pipeline stage"),
});

type FormValues = z.infer<typeof schema>;

export default function JobsPage() {
  const [showCreate, setShowCreate] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const navigate = useNavigate();
  const qc = useQueryClient();

  const { data: jobs, isLoading } = useQuery({
    queryKey: ["jobs", statusFilter],
    queryFn: () => jobsApi.list(statusFilter ? { status: statusFilter } : {}),
  });

  const { data: departments } = useQuery({
    queryKey: ["departments"],
    queryFn: jobsApi.departments,
  });

  const { data: lookups } = useQuery({
    queryKey: ["job-lookup-types"],
    queryFn: jobsApi.lookupTypes,
  });

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { headcount: 1, pipeline_stage_type_ids: [] } });

  const selectedStages = watch("pipeline_stage_type_ids");

  const createJob = useMutation({
    mutationFn: (data: JobCreate) => jobsApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["jobs"] });
      setShowCreate(false);
      reset();
    },
  });

  const onSubmit = (values: FormValues) => {
    createJob.mutate({
      ...values,
      requirements: values.requirements || undefined,
      location: values.location || undefined,
    });
  };

  const toggleStage = (id: number) => {
    const current = selectedStages || [];
    setValue(
      "pipeline_stage_type_ids",
      current.includes(id) ? current.filter((s) => s !== id) : [...current, id],
    );
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">Jobs</h1>
          <p className="text-sm text-gray-500 mt-1">Manage open requisitions</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
        >
          <Plus size={16} />
          New Job
        </button>
      </div>

      {/* Status filter */}
      <div className="flex gap-2 mb-6">
        {["", "OPEN", "DRAFT", "ON_HOLD", "CLOSED"].map((s) => (
          <button
            key={s}
            onClick={() => setStatusFilter(s)}
            className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
              statusFilter === s
                ? "bg-indigo-600 text-white border-indigo-600"
                : "bg-white text-gray-600 border-gray-200 hover:border-indigo-300"
            }`}
          >
            {s || "All"}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="text-gray-400 text-sm">Loading…</div>
      ) : (
        <div className="grid grid-cols-1 gap-3">
          {jobs?.items.map((job) => (
            <div
              key={job.job_id}
              onClick={() => navigate(`/jobs/${job.job_id}`)}
              className="bg-white border border-gray-200 rounded-xl p-5 flex items-center gap-4 cursor-pointer hover:border-indigo-300 hover:shadow-sm transition-all"
            >
              <div className="flex-shrink-0 w-10 h-10 bg-indigo-50 rounded-lg flex items-center justify-center">
                <Briefcase size={18} className="text-indigo-600" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3">
                  <span className="font-medium text-gray-900 truncate">{job.title}</span>
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[job.status]}`}>
                    {job.status}
                  </span>
                </div>
                <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
                  {job.dept_name && <span>{job.dept_name}</span>}
                  {job.location && (
                    <span className="flex items-center gap-1">
                      <MapPin size={11} />
                      {job.location}
                    </span>
                  )}
                  <span className="flex items-center gap-1">
                    <Users size={11} />
                    {job.open_applications} applicants
                  </span>
                  {job.level_name && <span>{job.level_name}</span>}
                </div>
              </div>
              <ChevronRight size={16} className="text-gray-400 flex-shrink-0" />
            </div>
          ))}
          {jobs?.items.length === 0 && (
            <div className="text-center py-16 text-gray-400">
              <Briefcase size={32} className="mx-auto mb-3 opacity-40" />
              <p className="text-sm">No jobs yet. Create your first requisition.</p>
            </div>
          )}
        </div>
      )}

      {/* Create Job Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">New Job Requisition</h2>
            </div>
            <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="col-span-2">
                  <label className="block text-xs font-medium text-gray-700 mb-1">Job Title *</label>
                  <input
                    {...register("title")}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    placeholder="e.g. Senior Backend Engineer"
                  />
                  {errors.title && <p className="text-red-500 text-xs mt-1">{errors.title.message}</p>}
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Department *</label>
                  <select {...register("dept_id")} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
                    <option value="">Select…</option>
                    {departments?.map((d) => (
                      <option key={d.dept_id} value={d.dept_id}>{d.dept_name}</option>
                    ))}
                  </select>
                  {errors.dept_id && <p className="text-red-500 text-xs mt-1">{errors.dept_id.message}</p>}
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Location</label>
                  <input
                    {...register("location")}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    placeholder="Remote / City"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Job Type *</label>
                  <select {...register("job_type_id", { valueAsNumber: true })} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
                    <option value="">Select…</option>
                    {lookups?.job_types.map((t) => (
                      <option key={t.job_type_id} value={t.job_type_id}>{t.type_name}</option>
                    ))}
                  </select>
                  {errors.job_type_id && <p className="text-red-500 text-xs mt-1">{errors.job_type_id.message}</p>}
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Level *</label>
                  <select {...register("level_id", { valueAsNumber: true })} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
                    <option value="">Select…</option>
                    {lookups?.employment_levels.map((l) => (
                      <option key={l.level_id} value={l.level_id}>{l.level_name}</option>
                    ))}
                  </select>
                  {errors.level_id && <p className="text-red-500 text-xs mt-1">{errors.level_id.message}</p>}
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Headcount</label>
                  <input
                    type="number"
                    min={1}
                    {...register("headcount", { valueAsNumber: true })}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                </div>

                <div className="col-span-2">
                  <label className="block text-xs font-medium text-gray-700 mb-1">Description *</label>
                  <textarea
                    {...register("description")}
                    rows={4}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
                    placeholder="Role overview, responsibilities…"
                  />
                  {errors.description && <p className="text-red-500 text-xs mt-1">{errors.description.message}</p>}
                </div>

                <div className="col-span-2">
                  <label className="block text-xs font-medium text-gray-700 mb-1">Requirements</label>
                  <textarea
                    {...register("requirements")}
                    rows={3}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
                    placeholder="Must-have skills, years of experience…"
                  />
                </div>

                <div className="col-span-2">
                  <label className="block text-xs font-medium text-gray-700 mb-2">Pipeline Stages *</label>
                  <div className="flex flex-wrap gap-2">
                    {lookups?.pipeline_stage_types.map((s) => (
                      <button
                        key={s.stage_type_id}
                        type="button"
                        onClick={() => toggleStage(s.stage_type_id)}
                        className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                          selectedStages?.includes(s.stage_type_id)
                            ? "bg-indigo-600 text-white border-indigo-600"
                            : "bg-white text-gray-600 border-gray-200 hover:border-indigo-300"
                        }`}
                      >
                        {s.stage_name}
                      </button>
                    ))}
                  </div>
                  {errors.pipeline_stage_type_ids && (
                    <p className="text-red-500 text-xs mt-1">{errors.pipeline_stage_type_ids.message}</p>
                  )}
                </div>
              </div>

              {createJob.isError && (
                <p className="text-red-500 text-sm">Something went wrong. Please try again.</p>
              )}

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => { setShowCreate(false); reset(); }}
                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting || createJob.isPending}
                  className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
                >
                  {createJob.isPending ? "Creating…" : "Create Job"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
