// Small design-system kit: buttons, cards, badges, inputs, tabs, dialogs, tooltips, switches.
import * as React from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import * as TabsPrimitive from "@radix-ui/react-tabs";
import * as TooltipPrimitive from "@radix-ui/react-tooltip";
import * as SwitchPrimitive from "@radix-ui/react-switch";
import { AlertTriangle, CheckCircle2, CircleDashed, Info, Loader2, X, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";

// --- Button --------------------------------------------------------------------------------------
type Variant = "primary" | "secondary" | "ghost" | "danger" | "outline" | "subtle";
type Size = "sm" | "md" | "lg" | "icon";

const variants: Record<Variant, string> = {
  primary: "bg-accent text-accent-ink hover:bg-accent/90 shadow-sm",
  secondary: "bg-raised text-ink border border-line hover:bg-ink/[0.04] shadow-sm",
  outline: "border border-line text-ink hover:bg-ink/[0.04]",
  ghost: "text-ink2 hover:text-ink hover:bg-ink/[0.06]",
  subtle: "bg-accent-soft text-accent hover:bg-accent-soft/70",
  danger: "bg-bad text-white hover:bg-bad/90 shadow-sm",
};
const sizes: Record<Size, string> = {
  sm: "h-7 px-2.5 text-[12.5px] gap-1.5 rounded-md",
  md: "h-9 px-3.5 text-[13.5px] gap-2 rounded-lg",
  lg: "h-11 px-5 text-[15px] gap-2 rounded-lg",
  icon: "h-8 w-8 rounded-lg justify-center",
};

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "secondary", size = "md", loading, disabled, children, ...props }, ref) => (
    <button
      ref={ref}
      disabled={disabled || loading}
      className={cn(
        "inline-flex items-center font-medium whitespace-nowrap transition-colors select-none",
        "disabled:opacity-50 disabled:pointer-events-none",
        variants[variant],
        sizes[size],
        className,
      )}
      {...props}
    >
      {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
      {children}
    </button>
  ),
);
Button.displayName = "Button";

// --- Card ----------------------------------------------------------------------------------------
export function Card({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("bg-surface border border-line rounded-xl shadow-card", className)} {...p} />;
}

export function CardHeader({
  title,
  subtitle,
  icon,
  actions,
  className,
}: {
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  icon?: React.ReactNode;
  actions?: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex items-start gap-3 px-4 pt-3.5 pb-2", className)}>
      {icon && <div className="mt-0.5 text-ink2">{icon}</div>}
      <div className="min-w-0 flex-1">
        <div className="font-semibold text-[14.5px] leading-tight">{title}</div>
        {subtitle && <div className="text-[12.5px] text-ink2 mt-0.5">{subtitle}</div>}
      </div>
      {actions && <div className="flex items-center gap-1.5 shrink-0">{actions}</div>}
    </div>
  );
}

// --- Badge ---------------------------------------------------------------------------------------
type Tone = "neutral" | "accent" | "good" | "warn" | "bad" | "serious";
const tones: Record<Tone, string> = {
  neutral: "bg-ink/[0.06] text-ink2",
  accent: "bg-accent-soft text-accent",
  good: "bg-good/10 text-[rgb(var(--good-ink))]",
  warn: "bg-warn/20 text-ink",
  serious: "bg-serious/20 text-ink",
  bad: "bg-bad/10 text-bad",
};
export function Badge({
  tone = "neutral",
  className,
  ...p
}: React.HTMLAttributes<HTMLSpanElement> & { tone?: Tone }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11.5px] font-medium whitespace-nowrap",
        tones[tone],
        className,
      )}
      {...p}
    />
  );
}

/** Status always pairs colour with an icon + label (never colour alone). */
export function StatusBadge({ status }: { status: string }) {
  const s = status.toLowerCase();
  if (s === "done")
    return (
      <Badge tone="good">
        <CheckCircle2 className="h-3 w-3" /> Done
      </Badge>
    );
  if (s.includes("progress"))
    return (
      <Badge tone="accent">
        <CircleDashed className="h-3 w-3" /> In progress
      </Badge>
    );
  if (s.includes("block"))
    return (
      <Badge tone="bad">
        <AlertTriangle className="h-3 w-3" /> Blocked
      </Badge>
    );
  return <Badge>To do</Badge>;
}

// --- Inputs --------------------------------------------------------------------------------------
export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...p }, ref) => (
    <input
      ref={ref}
      className={cn(
        "h-9 w-full rounded-lg border border-line bg-raised px-3 text-[13.5px] text-ink placeholder:text-muted",
        "focus:outline-none focus:ring-2 focus:ring-accent/40 focus:border-accent/60",
        className,
      )}
      {...p}
    />
  ),
);
Input.displayName = "Input";

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...p }, ref) => (
    <textarea
      ref={ref}
      className={cn(
        "w-full rounded-lg border border-line bg-raised px-3 py-2 text-[13.5px] text-ink placeholder:text-muted resize-none",
        "focus:outline-none focus:ring-2 focus:ring-accent/40 focus:border-accent/60",
        className,
      )}
      {...p}
    />
  ),
);
Textarea.displayName = "Textarea";

export function Select({ className, ...p }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        "h-9 rounded-lg border border-line bg-raised px-2.5 text-[13.5px] text-ink",
        "focus:outline-none focus:ring-2 focus:ring-accent/40",
        className,
      )}
      {...p}
    />
  );
}

export function Label({ className, ...p }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className={cn("text-[12.5px] font-medium text-ink2", className)} {...p} />;
}

export function Field({ label, hint, children }: { label: string; hint?: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <Label>{label}</Label>
      {children}
      {hint && <div className="text-[12px] text-muted">{hint}</div>}
    </div>
  );
}

// --- Switch --------------------------------------------------------------------------------------
export function Switch({
  checked,
  onCheckedChange,
  disabled,
  label,
  id,
}: {
  checked: boolean;
  onCheckedChange: (v: boolean) => void;
  disabled?: boolean;
  label?: React.ReactNode;
  id?: string;
}) {
  const auto = React.useId();
  const sid = id ?? auto;
  return (
    <div className="inline-flex items-center gap-2">
      <SwitchPrimitive.Root
        id={sid}
        checked={checked}
        onCheckedChange={onCheckedChange}
        disabled={disabled}
        className={cn(
          "relative h-5 w-9 shrink-0 rounded-full transition-colors disabled:opacity-50",
          checked ? "bg-accent" : "bg-ink/20",
        )}
      >
        <SwitchPrimitive.Thumb
          className={cn(
            "block h-4 w-4 rounded-full bg-white shadow transition-transform",
            checked ? "translate-x-[18px]" : "translate-x-0.5",
          )}
        />
      </SwitchPrimitive.Root>
      {label && (
        <label htmlFor={sid} className="text-[13px] text-ink2 select-none cursor-pointer">
          {label}
        </label>
      )}
    </div>
  );
}

// --- Tabs ----------------------------------------------------------------------------------------
export const Tabs = TabsPrimitive.Root;
export function TabsList({ className, ...p }: TabsPrimitive.TabsListProps) {
  return <TabsPrimitive.List className={cn("flex items-center gap-1 border-b border-line", className)} {...p} />;
}
export function TabsTrigger({ className, ...p }: TabsPrimitive.TabsTriggerProps) {
  return (
    <TabsPrimitive.Trigger
      className={cn(
        "relative -mb-px h-9 px-3 text-[13.5px] font-medium text-ink2 border-b-2 border-transparent",
        "hover:text-ink data-[state=active]:text-ink data-[state=active]:border-accent inline-flex items-center gap-1.5",
        className,
      )}
      {...p}
    />
  );
}
export const TabsContent = TabsPrimitive.Content;

// --- Tooltip -------------------------------------------------------------------------------------
export const TooltipProvider = TooltipPrimitive.Provider;
export function Tip({ content, children, side = "top" }: { content: React.ReactNode; children: React.ReactNode; side?: "top" | "bottom" | "left" | "right" }) {
  if (!content) return <>{children}</>;
  return (
    <TooltipPrimitive.Root delayDuration={250}>
      <TooltipPrimitive.Trigger asChild>{children}</TooltipPrimitive.Trigger>
      <TooltipPrimitive.Portal>
        <TooltipPrimitive.Content
          side={side}
          sideOffset={6}
          className="z-[80] max-w-xs rounded-md bg-ink px-2 py-1 text-[12px] text-plane shadow-pop animate-fade-in"
        >
          {content}
        </TooltipPrimitive.Content>
      </TooltipPrimitive.Portal>
    </TooltipPrimitive.Root>
  );
}

// --- Dialog --------------------------------------------------------------------------------------
export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
  wide,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  title: React.ReactNode;
  description?: React.ReactNode;
  children?: React.ReactNode;
  footer?: React.ReactNode;
  wide?: boolean;
}) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-[60] bg-black/30 backdrop-blur-[1px] animate-fade-in" />
        <DialogPrimitive.Content
          className={cn(
            "fixed left-1/2 top-[12vh] z-[61] -translate-x-1/2 w-[calc(100vw-32px)] rounded-xl border border-line bg-raised shadow-pop animate-fade-in",
            wide ? "max-w-3xl" : "max-w-lg",
          )}
        >
          <div className="flex items-start gap-3 px-5 pt-4">
            <div className="flex-1">
              <DialogPrimitive.Title className="text-[16px] font-semibold">{title}</DialogPrimitive.Title>
              {description && (
                <DialogPrimitive.Description className="text-[13px] text-ink2 mt-1">{description}</DialogPrimitive.Description>
              )}
            </div>
            <DialogPrimitive.Close asChild>
              <Button variant="ghost" size="icon" aria-label="Close">
                <X className="h-4 w-4" />
              </Button>
            </DialogPrimitive.Close>
          </div>
          <div className="px-5 py-4 max-h-[65vh] overflow-auto">{children}</div>
          {footer && <div className="flex justify-end gap-2 px-5 pb-4">{footer}</div>}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}

// --- Feedback ------------------------------------------------------------------------------------
export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn("h-4 w-4 animate-spin text-ink2", className)} />;
}

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 text-ink2 text-[13px] p-6">
      <Spinner /> {label}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  children,
  action,
  className,
}: {
  icon?: React.ReactNode;
  title: React.ReactNode;
  children?: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col items-center text-center px-6 py-10 gap-2", className)}>
      {icon && <div className="text-muted mb-1 [&>svg]:h-8 [&>svg]:w-8">{icon}</div>}
      <div className="font-semibold">{title}</div>
      {children && <div className="text-[13px] text-ink2 max-w-md">{children}</div>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function Callout({
  tone = "info",
  title,
  children,
  className,
}: {
  tone?: "info" | "good" | "warn" | "bad";
  title?: React.ReactNode;
  children?: React.ReactNode;
  className?: string;
}) {
  const map = {
    info: { cls: "border-accent/30 bg-accent-soft/50", icon: <Info className="h-4 w-4 text-accent" /> },
    good: { cls: "border-good/30 bg-good/[0.07]", icon: <CheckCircle2 className="h-4 w-4 text-good" /> },
    warn: { cls: "border-warn/50 bg-warn/[0.1]", icon: <AlertTriangle className="h-4 w-4 text-warn" /> },
    bad: { cls: "border-bad/30 bg-bad/[0.07]", icon: <XCircle className="h-4 w-4 text-bad" /> },
  }[tone];
  return (
    <div className={cn("flex gap-2.5 rounded-lg border px-3 py-2.5 text-[13px]", map.cls, className)}>
      <div className="mt-0.5 shrink-0">{map.icon}</div>
      <div className="min-w-0">
        {title && <div className="font-semibold mb-0.5">{title}</div>}
        <div className="text-ink2 [&_code]:font-mono [&_code]:text-[12px]">{children}</div>
      </div>
    </div>
  );
}

export function Progress({ value, max = 1, className, tone = "accent" }: { value: number; max?: number; className?: string; tone?: "accent" | "good" }) {
  const p = max > 0 ? Math.max(0, Math.min(1, value / max)) : 0;
  return (
    <div className={cn("h-1.5 w-full rounded-full", tone === "good" ? "bg-good/15" : "bg-accent/15", className)} role="progressbar" aria-valuenow={value} aria-valuemax={max}>
      <div className={cn("h-full rounded-full transition-all", tone === "good" ? "bg-good" : "bg-accent")} style={{ width: `${p * 100}%` }} />
    </div>
  );
}

export function Kbd({ children }: { children: React.ReactNode }) {
  return (
    <kbd className="inline-flex h-5 min-w-5 items-center justify-center rounded border border-line bg-raised px-1 font-mono text-[10.5px] text-ink2 shadow-sm">
      {children}
    </kbd>
  );
}

export function SectionTitle({ children, actions }: { children: React.ReactNode; actions?: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-2 mb-2">
      <h2 className="text-[12px] font-semibold uppercase tracking-wide text-muted">{children}</h2>
      {actions}
    </div>
  );
}

export function StatTile({ label, value, sub, icon }: { label: string; value: React.ReactNode; sub?: React.ReactNode; icon?: React.ReactNode }) {
  return (
    <Card className="px-4 py-3">
      <div className="flex items-center gap-1.5 text-[12.5px] text-ink2">
        {icon}
        {label}
      </div>
      <div className="mt-1 text-[22px] font-semibold leading-tight">{value}</div>
      {sub && <div className="text-[12px] text-muted mt-0.5">{sub}</div>}
    </Card>
  );
}
