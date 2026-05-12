import { DragDropContext, Droppable, Draggable, type DropResult } from "@hello-pangea/dnd";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { User, Mail } from "lucide-react";
import { applicationsApi, type ApplicationOut, type KanbanBoard as KanbanBoardType } from "@/api/applications";

const STATUS_DOT: Record<string, string> = {
  ACTIVE: "bg-green-400",
  HIRED: "bg-blue-400",
  REJECTED: "bg-red-400",
  WITHDRAWN: "bg-gray-400",
  ON_HOLD: "bg-yellow-400",
};

function ApplicationCard({ app, index }: { app: ApplicationOut; index: number }) {
  return (
    <Draggable draggableId={app.application_id} index={index}>
      {(provided, snapshot) => (
        <div
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          className={`bg-white border border-gray-200 rounded-xl p-3 mb-2 cursor-grab select-none transition-shadow ${
            snapshot.isDragging ? "shadow-lg rotate-1 border-indigo-300" : "hover:border-indigo-200 hover:shadow-sm"
          }`}
        >
          <div className="flex items-start gap-2">
            <div className="flex-shrink-0 w-7 h-7 bg-indigo-50 rounded-full flex items-center justify-center">
              <User size={13} className="text-indigo-500" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 truncate">{app.candidate_name}</p>
              <p className="text-xs text-gray-400 truncate flex items-center gap-1 mt-0.5">
                <Mail size={10} />
                {app.candidate_email}
              </p>
            </div>
            <div className={`w-2 h-2 rounded-full mt-1 flex-shrink-0 ${STATUS_DOT[app.status_name ?? ""] ?? "bg-gray-300"}`} />
          </div>
          <div className="mt-2 text-xs text-gray-400">
            {new Date(app.applied_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
          </div>
        </div>
      )}
    </Draggable>
  );
}

interface Props {
  board: KanbanBoardType;
  jobId: string;
}

export default function KanbanBoard({ board, jobId }: Props) {
  const qc = useQueryClient();

  const advance = useMutation({
    mutationFn: ({ appId, stageId }: { appId: string; stageId: string }) =>
      applicationsApi.advance(appId, stageId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["kanban", jobId] }),
  });

  const onDragEnd = (result: DropResult) => {
    const { draggableId, destination } = result;
    if (!destination) return;

    const targetStageId = destination.droppableId;
    const app = board.columns
      .flatMap((c) => c.applications)
      .find((a) => a.application_id === draggableId);

    if (!app || app.current_stage_id === targetStageId) return;

    advance.mutate({ appId: draggableId, stageId: targetStageId });
  };

  return (
    <DragDropContext onDragEnd={onDragEnd}>
      <div className="flex gap-4 overflow-x-auto pb-4">
        {board.columns.map((col) => (
          <div key={col.stage_id} className="flex-shrink-0 w-64">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
                {col.stage_name}
              </h3>
              <span className="text-xs text-gray-400 bg-gray-100 px-2 py-0.5 rounded-full">
                {col.applications.length}
              </span>
            </div>
            <Droppable droppableId={col.stage_id}>
              {(provided, snapshot) => (
                <div
                  ref={provided.innerRef}
                  {...provided.droppableProps}
                  className={`min-h-24 rounded-xl p-2 transition-colors ${
                    snapshot.isDraggingOver ? "bg-indigo-50 border-2 border-dashed border-indigo-200" : "bg-gray-50"
                  }`}
                >
                  {col.applications.map((app, idx) => (
                    <ApplicationCard key={app.application_id} app={app} index={idx} />
                  ))}
                  {provided.placeholder}
                  {col.applications.length === 0 && !snapshot.isDraggingOver && (
                    <p className="text-xs text-gray-300 text-center py-4">Drop here</p>
                  )}
                </div>
              )}
            </Droppable>
          </div>
        ))}
      </div>
    </DragDropContext>
  );
}
