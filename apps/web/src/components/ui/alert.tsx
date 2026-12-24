import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const alertVariants = cva(
  "grid w-full grid-cols-[1.5rem_1fr] items-start gap-x-3 rounded-lg px-4 py-4 [&>svg]:mt-0.5 [&>svg]:size-6",
  {
    variants: {
      variant: {
        default: "border bg-card",
        high: "bg-high-soft text-high",
        medium: "bg-medium-soft text-medium",
        low: "bg-low-soft text-low",
      },
    },
    defaultVariants: { variant: "default" },
  },
);

function Alert({ className, variant, ...props }: React.ComponentProps<"div"> & VariantProps<typeof alertVariants>) {
  return <div data-slot="alert" className={cn(alertVariants({ variant }), className)} {...props} />;
}

function AlertTitle({ className, ...props }: React.ComponentProps<"h2">) {
  return <h2 data-slot="alert-title" className={cn("col-start-2 text-xl font-semibold tracking-tight", className)} {...props} />;
}

function AlertDescription({ className, ...props }: React.ComponentProps<"p">) {
  return <p data-slot="alert-description" className={cn("col-start-2 mt-1 text-base text-foreground", className)} {...props} />;
}

export { Alert, AlertTitle, AlertDescription };
