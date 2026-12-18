import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  ScanText,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import type { EmbeddingStatus, ProcessingStatus } from "@/types/document";

interface StatusBadgeProps {
  status: ProcessingStatus;
  embeddingStatus?: EmbeddingStatus;
}

export function StatusBadge({ status, embeddingStatus }: StatusBadgeProps) {
  if (status === "FAILED" || embeddingStatus === "FAILED") {
    return (
      <Badge tone="danger">
        <XCircle className="h-3 w-3" />
        Failed
      </Badge>
    );
  }
  if (status === "NEEDS_OCR") {
    return (
      <Badge tone="warning">
        <ScanText className="h-3 w-3" />
        OCR Required
      </Badge>
    );
  }
  if (status === "UPLOADED") {
    return (
      <Badge tone="neutral">
        <Clock className="h-3 w-3" />
        Uploading
      </Badge>
    );
  }
  if (status === "PROCESSING" || embeddingStatus === "PROCESSING") {
    return (
      <Badge tone="info">
        <Loader2 className="h-3 w-3 animate-spin" />
        Processing
      </Badge>
    );
  }
  if (status === "COMPLETED") {
    return (
      <Badge tone="success">
        <CheckCircle2 className="h-3 w-3" />
        Ready
      </Badge>
    );
  }
  return (
    <Badge tone="neutral">
      <AlertTriangle className="h-3 w-3" />
      {status}
    </Badge>
  );
}
