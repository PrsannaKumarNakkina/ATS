import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Shield, Trash2 } from "lucide-react";
import { api } from "@/api/client";

interface UserOut {
  user_id: string;
  first_name: string;
  last_name: string;
  email: string;
  role_id: number;
  role_name: string | null;
  dept_id: string | null;
  dept_name: string | null;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

const schema = z.object({
  first_name: z.string().min(1, "Required"),
  last_name: z.string().min(1, "Required"),
  email: z.string().email("Invalid email"),
  password: z.string().min(8, "Min 8 characters"),
  role_id: z.number().min(1, "Select role"),
});
type FormValues = z.infer<typeof schema>;

export default function AdminPage() {
  const [showCreate, setShowCreate] = useState(false);
  const qc = useQueryClient();

  const { data: users, isLoading } = useQuery({
    queryKey: ["users"],
    queryFn: () => api.get<UserOut[]>("/users").then((r) => r.data),
  });

  const { data: roles } = useQuery({
    queryKey: ["roles"],
    queryFn: () => api.get<{ role_id: number; role_name: string }[]>("/users/lookup/roles").then((r) => r.data),
  });

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormValues>({
    resolver: zodResolver(schema),
  });

  const createUser = useMutation({
    mutationFn: (data: FormValues) => api.post<UserOut>("/users", data).then((r) => r.data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["users"] }); setShowCreate(false); reset(); },
  });

  const deactivate = useMutation({
    mutationFn: (userId: string) => api.delete(`/users/${userId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
  });

  const onSubmit = (values: FormValues) => createUser.mutate(values);

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">User Management</h1>
          <p className="text-sm text-gray-500 mt-1">Manage team members and their roles</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
        >
          <Plus size={16} />
          Add User
        </button>
      </div>

      {isLoading ? (
        <div className="text-gray-400 text-sm">Loading…</div>
      ) : (
        <div className="space-y-2">
          {users?.map((u) => (
            <div key={u.user_id} className="bg-white border border-gray-200 rounded-xl px-5 py-4 flex items-center gap-4">
              <div className="w-9 h-9 bg-indigo-50 rounded-full flex items-center justify-center text-indigo-600 text-sm font-semibold flex-shrink-0">
                {u.first_name[0]}{u.last_name[0]}
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-gray-900">{u.first_name} {u.last_name}</p>
                <p className="text-xs text-gray-400">{u.email}</p>
              </div>
              <div className="flex items-center gap-3">
                <span className="flex items-center gap-1 text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
                  <Shield size={10} />
                  {u.role_name}
                </span>
                {u.dept_name && <span className="text-xs text-gray-400">{u.dept_name}</span>}
                {!u.is_active && <span className="text-xs text-red-500">Deactivated</span>}
              </div>
              {u.is_active && (
                <button
                  onClick={() => { if (confirm("Deactivate this user?")) deactivate.mutate(u.user_id); }}
                  className="text-gray-300 hover:text-red-400 transition-colors"
                >
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {showCreate && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md">
            <div className="p-5 border-b border-gray-100">
              <h2 className="font-semibold text-gray-900">New Team Member</h2>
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
                <label className="block text-xs font-medium text-gray-700 mb-1">Password *</label>
                <input {...register("password")} type="password" className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
                {errors.password && <p className="text-red-500 text-xs mt-1">{errors.password.message}</p>}
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Role *</label>
                <select {...register("role_id", { valueAsNumber: true })} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
                  <option value="">Select…</option>
                  {roles?.map((r) => (
                    <option key={r.role_id} value={r.role_id}>{r.role_name}</option>
                  ))}
                </select>
                {errors.role_id && <p className="text-red-500 text-xs mt-1">{errors.role_id.message}</p>}
              </div>

              {createUser.isError && <p className="text-red-500 text-sm">Something went wrong.</p>}

              <div className="flex justify-end gap-3 pt-1">
                <button type="button" onClick={() => { setShowCreate(false); reset(); }} className="text-sm text-gray-500 hover:text-gray-800 transition-colors">Cancel</button>
                <button type="submit" disabled={isSubmitting || createUser.isPending} className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors">
                  {createUser.isPending ? "Adding…" : "Add User"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
