type Props = { status: "uploading" | "failed" | "done" };

/** Design-system status badge: icon plus text, never colour alone. */
export function StatusBadge({ status }: Props) {
  const text = { uploading: "Uploading", failed: "Failed", done: "Done" }[status];
  return <span className={`ds-badge ds-badge-${status}`} role="status">{text}</span>;
}
