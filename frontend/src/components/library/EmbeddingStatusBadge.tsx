import { CheckCircle2, CircleDashed, Loader2, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import type { EmbeddingStatus } from "@/types/document";

interface EmbeddingStatusBadgeProps {
  status: EmbeddingStatus;
}

export function EmbeddingStatusBadge({ status }: EmbeddingStatusBadgeProps) {
  switch (status) {
    case "COMPLETED":
      return (
        <Badge tone="success">
          <CheckCircle2 className="h-3 w-3" />
          Search Ready
        </Badge>
      );
    case "PROCESSING":
      return (
        <Badge tone="info">
          <Loader2 className="h-3 w-3 animate-spin" />
          Indexing
        </Badge>
      );
    case "FAILED":
      return (
        <Badge tone="danger">
          <XCircle className="h-3 w-3" />
          Index Failed
        </Badge>
      );
    case "NOT_STARTED":
    default:
      return (
        <Badge tone="neutral">
          <CircleDashed className="h-3 w-3" />
          Not Indexed
        </Badge>
      );
  }
}
