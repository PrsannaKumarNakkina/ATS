import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Clock, CheckCircle2, AlertCircle } from "lucide-react";
import { examsApi } from "@/api/exams";

function useCountdown(startedAt: string | null, timeLimitMins: number | null) {
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);

  useEffect(() => {
    if (!startedAt || !timeLimitMins) return;
    const endTime = new Date(startedAt).getTime() + timeLimitMins * 60 * 1000;

    const tick = () => {
      const remaining = Math.max(0, Math.floor((endTime - Date.now()) / 1000));
      setSecondsLeft(remaining);
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [startedAt, timeLimitMins]);

  return secondsLeft;
}

function formatTime(seconds: number) {
  const m = Math.floor(seconds / 60).toString().padStart(2, "0");
  const s = (seconds % 60).toString().padStart(2, "0");
  return `${m}:${s}`;
}

export default function ExamPortalPage() {
  const { token } = useParams<{ token: string }>();
  const [answers, setAnswers] = useState<Record<string, { selected_option_id?: string; text_answer?: string }>>({});
  const [submitted, setSubmitted] = useState(false);
  const [submitResult, setSubmitResult] = useState<{ total_score: number; max_score: number } | null>(null);

  const { data: exam, isLoading, isError, error } = useQuery({
    queryKey: ["exam-portal", token],
    queryFn: () => examsApi.getPortal(token!),
    enabled: !!token,
    retry: false,
  });

  const secondsLeft = useCountdown(exam?.started_at ?? null, exam?.time_limit_mins ?? null);

  const submit = useMutation({
    mutationFn: () => {
      const answersArr = Object.entries(answers).map(([qid, ans]) => ({
        question_id: qid,
        selected_option_id: ans.selected_option_id,
        text_answer: ans.text_answer,
      }));
      return examsApi.submitExam(token!, answersArr);
    },
    onSuccess: (data) => {
      setSubmitted(true);
      setSubmitResult(data);
    },
  });

  // Auto-submit when timer hits 0
  useEffect(() => {
    if (secondsLeft === 0 && !submitted && exam) {
      submit.mutate();
    }
  }, [secondsLeft, submitted, exam]);

  const setMcqAnswer = (questionId: string, optionId: string) => {
    setAnswers((prev) => ({ ...prev, [questionId]: { selected_option_id: optionId } }));
  };

  const setTextAnswer = (questionId: string, text: string) => {
    setAnswers((prev) => ({ ...prev, [questionId]: { text_answer: text } }));
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-400">Loading exam…</p>
      </div>
    );
  }

  if (isError) {
    const msg = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? "Invalid or expired exam link.";
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-md text-center">
          <AlertCircle size={40} className="mx-auto mb-4 text-red-400" />
          <h1 className="text-xl font-semibold text-gray-900 mb-2">Exam Unavailable</h1>
          <p className="text-gray-500 text-sm">{msg}</p>
        </div>
      </div>
    );
  }

  if (submitted || exam?.completed_at) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-md text-center">
          <CheckCircle2 size={48} className="mx-auto mb-4 text-green-500" />
          <h1 className="text-xl font-semibold text-gray-900 mb-2">Exam Submitted</h1>
          {submitResult ? (
            <p className="text-gray-500 text-sm">
              Your score: <strong>{submitResult.total_score}</strong> / {submitResult.max_score} points.
              Results will be reviewed by the recruitment team.
            </p>
          ) : (
            <p className="text-gray-500 text-sm">Your responses have been recorded. The recruitment team will be in touch.</p>
          )}
        </div>
      </div>
    );
  }

  if (!exam) return null;

  const answeredCount = Object.keys(answers).length;
  const totalQuestions = exam.questions.length;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-3xl mx-auto px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-base font-semibold text-gray-900">{exam.bank_title}</h1>
            <p className="text-xs text-gray-400">{answeredCount}/{totalQuestions} answered</p>
          </div>
          {secondsLeft !== null && (
            <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium ${secondsLeft < 300 ? "bg-red-50 text-red-600" : "bg-gray-100 text-gray-700"}`}>
              <Clock size={14} />
              {formatTime(secondsLeft)}
            </div>
          )}
        </div>
        {/* Progress bar */}
        <div className="h-1 bg-gray-100">
          <div
            className="h-full bg-indigo-500 transition-all"
            style={{ width: `${totalQuestions ? (answeredCount / totalQuestions) * 100 : 0}%` }}
          />
        </div>
      </div>

      {/* Questions */}
      <div className="max-w-3xl mx-auto px-6 py-8 space-y-6">
        {exam.questions.map((q, idx) => (
          <div key={q.question_id} className="bg-white rounded-xl border border-gray-200 p-6">
            <div className="flex items-start gap-3 mb-4">
              <span className="flex-shrink-0 w-7 h-7 bg-indigo-50 rounded-full flex items-center justify-center text-xs font-semibold text-indigo-600">
                {idx + 1}
              </span>
              <div className="flex-1">
                <p className="text-sm font-medium text-gray-900 leading-relaxed">{q.question_text}</p>
                <p className="text-xs text-gray-400 mt-1">{q.max_points} point{q.max_points !== 1 ? "s" : ""}</p>
              </div>
            </div>

            {q.type_id === 1 ? (
              <div className="space-y-2 ml-10">
                {q.options.map((opt) => (
                  <label
                    key={opt.option_id}
                    className={`flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${
                      answers[q.question_id]?.selected_option_id === opt.option_id
                        ? "border-indigo-400 bg-indigo-50"
                        : "border-gray-200 hover:border-indigo-200 hover:bg-gray-50"
                    }`}
                  >
                    <div className={`w-4 h-4 rounded-full border-2 flex items-center justify-center flex-shrink-0 ${
                      answers[q.question_id]?.selected_option_id === opt.option_id
                        ? "border-indigo-500"
                        : "border-gray-300"
                    }`}>
                      {answers[q.question_id]?.selected_option_id === opt.option_id && (
                        <div className="w-2 h-2 rounded-full bg-indigo-500" />
                      )}
                    </div>
                    <input
                      type="radio"
                      name={q.question_id}
                      value={opt.option_id}
                      checked={answers[q.question_id]?.selected_option_id === opt.option_id}
                      onChange={() => setMcqAnswer(q.question_id, opt.option_id)}
                      className="sr-only"
                    />
                    <span className="text-sm text-gray-700">{opt.option_text}</span>
                  </label>
                ))}
              </div>
            ) : (
              <textarea
                rows={5}
                value={answers[q.question_id]?.text_answer ?? ""}
                onChange={(e) => setTextAnswer(q.question_id, e.target.value)}
                placeholder="Type your answer here…"
                className="w-full ml-10 border border-gray-200 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
              />
            )}
          </div>
        ))}

        {/* Submit */}
        <div className="flex justify-end pt-4 pb-12">
          <button
            onClick={() => submit.mutate()}
            disabled={submit.isPending}
            className="bg-indigo-600 text-white px-6 py-2.5 rounded-xl text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
          >
            {submit.isPending ? "Submitting…" : "Submit Exam"}
          </button>
        </div>
      </div>
    </div>
  );
}
