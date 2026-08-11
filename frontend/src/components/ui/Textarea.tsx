import { forwardRef, type TextareaHTMLAttributes } from "react";

interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  error?: string;
  /** Girilen/kalan karakter sayacını göstermek için. maxLength ile birlikte kullanılır. */
  showCount?: boolean;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, error, id, className, showCount, ...props }, ref) => {
    const textareaId = id ?? props.name;
    const value = typeof props.value === "string" ? props.value : "";

    return (
      <div className="flex flex-col gap-1.5">
        <div className="flex items-baseline justify-between gap-3">
          <label htmlFor={textareaId} className="text-sm font-medium text-foreground">
            {label}
          </label>
          {showCount && props.maxLength ? (
            <span className="text-xs text-foreground-muted tabular-nums">
              {value.length}/{props.maxLength}
            </span>
          ) : null}
        </div>
        <textarea
          ref={ref}
          id={textareaId}
          className={`min-h-32 resize-y rounded-lg border bg-surface-sunken px-3.5 py-2.5 text-sm leading-relaxed shadow-[inset_0_1px_2px_rgba(0,0,0,0.3)] outline-none transition-all focus:border-brand focus:shadow-[inset_0_1px_2px_rgba(0,0,0,0.3),0_0_0_3px_rgba(0,227,160,0.15)] ${
            error ? "border-danger" : "border-border"
          } ${className ?? ""}`}
          {...props}
        />
        {error && <p className="text-xs text-danger">{error}</p>}
      </div>
    );
  }
);
Textarea.displayName = "Textarea";
