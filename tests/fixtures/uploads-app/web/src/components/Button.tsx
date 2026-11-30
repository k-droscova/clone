type Props = { children: React.ReactNode; onClick: () => void; variant?: "primary" | "secondary" | "icon"; label?: string };

/** Design-system button. `variant="icon"` renders a 44×44 px target and requires `label` for its accessible name. */
export function Button({ children, onClick, variant = "primary", label }: Props) {
  return (
    <button className={`ds-button ds-${variant}`} onClick={onClick} aria-label={variant === "icon" ? label : undefined}>
      {children}
    </button>
  );
}
