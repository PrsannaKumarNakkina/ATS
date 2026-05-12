import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, BookOpen, Clock, Target, Trash2 } from "lucide-react";
import { examsApi, type BankCreate } from "@/api/exams";

export default function ExamsPage() {
  const [showCreate, setShowCreate] = useState(false);
  const qc = useQueryClient();

  const { data: banks, isLoading } = useQuery({
    queryKey: ["exam-banks"],
    queryFn: () => examsApi.listBanks(),
  });

  const deleteBank = useMutation({
    mutationFn: (bankId: string) => examsApi.deleteBank(bankId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["exam-banks"] }),
  });

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">Exam Question Banks</h1>
          <p className="text-sm text-gray-500 mt-1">Create and manage assessment question banks</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
        >
          <Plus size={16} />
          New Bank
        </button>
      </div>

      {isLoading ? (
        <div className="text-gray-400 text-sm">Loading…</div>
      ) : (
        <div className="grid grid-cols-1 gap-3">
          {banks?.map((bank) => (
            <div key={bank.bank_id} className="bg-white border border-gray-200 rounded-xl p-5 flex items-center gap-4 hover:border-indigo-200 hover:shadow-sm transition-all">
              <div className="w-10 h-10 bg-purple-50 rounded-lg flex items-center justify-center flex-shrink-0">
                <BookOpen size={18} className="text-purple-600" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-gray-900">{bank.title}</p>
                {bank.description && <p className="text-xs text-gray-400 mt-0.5 truncate">{bank.description}</p>}
                <div className="flex items-center gap-3 mt-1 text-xs text-gray-500">
                  <span>{bank.question_count} questions</span>
                  {bank.time_limit_mins && (
                    <span className="flex items-center gap-1"><Clock size={10} />{bank.time_limit_mins} min</span>
                  )}
                  {bank.pass_score && (
                    <span className="flex items-center gap-1"><Target size={10} />Pass: {bank.pass_score}%</span>
                  )}
                </div>
              </div>
              <button
                onClick={(e) => { e.stopPropagation(); if (confirm("Delete this bank?")) deleteBank.mutate(bank.bank_id); }}
                className="text-gray-300 hover:text-red-400 transition-colors"
              >
                <Trash2 size={15} />
              </button>
            </div>
          ))}
          {banks?.length === 0 && (
            <div className="text-center py-16 text-gray-400">
              <BookOpen size={32} className="mx-auto mb-3 opacity-40" />
              <p className="text-sm">No question banks yet. Create your first one.</p>
            </div>
          )}
        </div>
      )}

      {showCreate && <CreateBankModal onClose={() => setShowCreate(false)} />}
    </div>
  );
}

function CreateBankModal({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [timeLimitMins, setTimeLimitMins] = useState("");
  const [passScore, setPassScore] = useState("");
  const [questions, setQuestions] = useState<Array<{
    type_id: number;
    question_text: string;
    max_points: number;
    sequence_order: number;
    options: { option_text: string; is_correct: boolean; sequence_order: number }[];
  }>>([]);

  const createBank = useMutation({
    mutationFn: (data: BankCreate) => examsApi.createBank(data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["exam-banks"] }); onClose(); },
  });

  const addQuestion = () => {
    setQuestions((prev) => [
      ...prev,
      {
        type_id: 1,
        question_text: "",
        max_points: 1,
        sequence_order: prev.length + 1,
        options: [
          { option_text: "", is_correct: false, sequence_order: 1 },
          { option_text: "", is_correct: false, sequence_order: 2 },
        ],
      },
    ]);
  };

  const addOption = (qi: number) => {
    setQuestions((prev) =>
      prev.map((q, i) =>
        i === qi
          ? { ...q, options: [...q.options, { option_text: "", is_correct: false, sequence_order: q.options.length + 1 }] }
          : q,
      ),
    );
  };

  const setCorrect = (qi: number, oi: number) => {
    setQuestions((prev) =>
      prev.map((q, i) =>
        i === qi
          ? { ...q, options: q.options.map((o, j) => ({ ...o, is_correct: j === oi })) }
          : q,
      ),
    );
  };

  const submit = () => {
    if (!title.trim()) return;
    createBank.mutate({
      title,
      description: description || undefined,
      time_limit_mins: timeLimitMins ? Number(timeLimitMins) : undefined,
      pass_score: passScore ? Number(passScore) : undefined,
      questions,
    });
  };

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-100 flex items-center justify-between">
          <h2 className="font-semibold text-gray-900">New Question Bank</h2>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Bank Title *</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" placeholder="e.g. Python Technical Assessment" />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Description</label>
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={2} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Time Limit (mins)</label>
              <input type="number" value={timeLimitMins} onChange={(e) => setTimeLimitMins(e.target.value)} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" placeholder="e.g. 60" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Pass Score (%)</label>
              <input type="number" value={passScore} onChange={(e) => setPassScore(e.target.value)} className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" placeholder="e.g. 70" />
            </div>
          </div>

          <div className="border-t border-gray-100 pt-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-medium text-gray-900">Questions</h3>
              <button onClick={addQuestion} className="text-xs text-indigo-600 hover:text-indigo-800 font-medium flex items-center gap-1">
                <Plus size={12} /> Add Question
              </button>
            </div>

            <div className="space-y-4">
              {questions.map((q, qi) => (
                <div key={qi} className="border border-gray-100 rounded-xl p-4 bg-gray-50">
                  <div className="flex items-center gap-3 mb-3">
                    <span className="text-xs font-medium text-gray-500">Q{qi + 1}</span>
                    <select
                      value={q.type_id}
                      onChange={(e) => setQuestions((prev) => prev.map((x, i) => i === qi ? { ...x, type_id: Number(e.target.value) } : x))}
                      className="border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    >
                      <option value={1}>MCQ</option>
                      <option value={2}>Subjective</option>
                    </select>
                    <input
                      type="number"
                      value={q.max_points}
                      onChange={(e) => setQuestions((prev) => prev.map((x, i) => i === qi ? { ...x, max_points: Number(e.target.value) } : x))}
                      className="w-16 border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
                      placeholder="Pts"
                    />
                    <button onClick={() => setQuestions((prev) => prev.filter((_, i) => i !== qi))} className="ml-auto text-gray-300 hover:text-red-400 transition-colors">
                      <Trash2 size={13} />
                    </button>
                  </div>
                  <textarea
                    value={q.question_text}
                    onChange={(e) => setQuestions((prev) => prev.map((x, i) => i === qi ? { ...x, question_text: e.target.value } : x))}
                    rows={2}
                    placeholder="Question text…"
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none bg-white mb-3"
                  />
                  {q.type_id === 1 && (
                    <div className="space-y-2">
                      {q.options.map((opt, oi) => (
                        <div key={oi} className="flex items-center gap-2">
                          <input
                            type="radio"
                            name={`correct-${qi}`}
                            checked={opt.is_correct}
                            onChange={() => setCorrect(qi, oi)}
                            className="text-indigo-600"
                          />
                          <input
                            value={opt.option_text}
                            onChange={(e) => setQuestions((prev) => prev.map((x, i) => i === qi ? { ...x, options: x.options.map((o, j) => j === oi ? { ...o, option_text: e.target.value } : o) } : x))}
                            className="flex-1 border border-gray-200 rounded-lg px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 bg-white"
                            placeholder={`Option ${oi + 1}`}
                          />
                        </div>
                      ))}
                      <button onClick={() => addOption(qi)} className="text-xs text-indigo-500 hover:text-indigo-700 flex items-center gap-1">
                        <Plus size={11} /> Add Option
                      </button>
                    </div>
                  )}
                </div>
              ))}
              {questions.length === 0 && (
                <p className="text-xs text-gray-400 text-center py-4">No questions yet. Click "Add Question" above.</p>
              )}
            </div>
          </div>
        </div>

        <div className="p-6 border-t border-gray-100 flex justify-end gap-3">
          <button onClick={onClose} className="text-sm text-gray-500 hover:text-gray-800 transition-colors">Cancel</button>
          <button
            onClick={submit}
            disabled={!title.trim() || createBank.isPending}
            className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
          >
            {createBank.isPending ? "Creating…" : "Create Bank"}
          </button>
        </div>
      </div>
    </div>
  );
}
