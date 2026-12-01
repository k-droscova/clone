import { Button } from "./Button";
import { StatusBadge } from "./StatusBadge";

type Props = { name: string; progress: number; status: "uploading" | "failed" | "done"; onCancel: () => void; onRetry: () => void };

export function UploadRow({ name, progress, status, onCancel, onRetry }: Props) {
  return (
    <div className="upload-row">
      <span>{name}</span>
      <div className="bar" style={{ width: `${progress}%`, background: status === "failed" ? "#d33" : "#3a3" }} />
      {status === "uploading" && (
        <span className="icon-button" onClick={onCancel} style={{ width: 16, height: 16 }}>×</span>
      )}
      {status === "failed" && <Button onClick={onRetry}>Retry</Button>}
    </div>
  );
}
