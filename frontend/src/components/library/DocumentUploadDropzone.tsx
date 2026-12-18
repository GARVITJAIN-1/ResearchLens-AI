"use client";

import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Loader2,
  Trash2,
  UploadCloud,
  X,
} from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { uploadDocuments } from "@/lib/api";
import type { DocumentUploadResponse } from "@/types/document";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

interface DocumentUploadDropzoneProps {
  onUploadComplete: () => void;
}

export function DocumentUploadDropzone({ onUploadComplete }: DocumentUploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<number>(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [batchResult, setBatchResult] = useState<DocumentUploadResponse | null>(null);

  const addFiles = (incoming: FileList | File[]) => {
    setErrorMessage(null);
    setBatchResult(null);
    const incomingArray = Array.from(incoming);
    setSelectedFiles((prev) => {
      const existingKeys = new Set(prev.map((f) => `${f.name}:${f.size}`));
      const next = [...prev];
      for (const file of incomingArray) {
        const key = `${file.name}:${file.size}`;
        if (!existingKeys.has(key)) {
          next.push(file);
          existingKeys.add(key);
        }
      }
      return next;
    });
  };

  const handleDragOver = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    if (!uploading) setIsDragging(true);
  };

  const handleDragLeave = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDragging(false);
    if (uploading) return;
    if (event.dataTransfer.files && event.dataTransfer.files.length > 0) {
      addFiles(event.dataTransfer.files);
    }
  };

  const removeQueuedFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0 || uploading) return;
    setUploading(true);
    setProgress(0);
    setErrorMessage(null);
    setBatchResult(null);

    try {
      const result = await uploadDocuments(selectedFiles, {
        onProgress: setProgress,
      });
      setBatchResult(result);
      setSelectedFiles([]);
      onUploadComplete();
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to upload PDFs.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <Card>
      <CardContent className="space-y-4">
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
            isDragging
              ? "border-indigo-500 bg-indigo-50/70"
              : "border-slate-200 bg-slate-50/70 hover:border-slate-300"
          }`}
        >
          <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 bg-white text-indigo-600 shadow-sm">
            <UploadCloud className="h-5 w-5" />
          </div>
          <h2 className="mt-3 text-sm font-semibold text-slate-900">
            Upload research papers
          </h2>
          <p className="mt-1 max-w-md text-xs text-slate-500">
            Drag and drop PDF files here, or browse from your computer (up to 25 MB and 200 pages
            per paper).
          </p>

          <input
            ref={inputRef}
            type="file"
            accept=".pdf,application/pdf"
            multiple
            className="hidden"
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                addFiles(e.target.files);
                e.target.value = "";
              }
            }}
          />

          <div className="mt-4">
            <button
              type="button"
              disabled={uploading}
              onClick={() => inputRef.current?.click()}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-medium text-slate-700 shadow-sm transition-colors hover:bg-slate-50 disabled:opacity-50"
            >
              <FileText className="h-3.5 w-3.5 text-indigo-600" />
              Browse PDF Files
            </button>
          </div>
        </div>

        {selectedFiles.length > 0 ? (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold text-slate-800">
                Selected ({selectedFiles.length} {selectedFiles.length === 1 ? "file" : "files"})
              </p>
              <button
                type="button"
                disabled={uploading}
                onClick={() => setSelectedFiles([])}
                className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800 disabled:opacity-50"
              >
                <Trash2 className="h-3 w-3" />
                Clear all
              </button>
            </div>

            <ul className="max-h-40 space-y-1.5 overflow-y-auto">
              {selectedFiles.map((file, idx) => (
                <li
                  key={`${file.name}-${file.size}-${idx}`}
                  className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <FileText className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                    <span className="truncate font-medium text-slate-800">{file.name}</span>
                    <span className="shrink-0 text-slate-400">({formatBytes(file.size)})</span>
                  </div>
                  <button
                    type="button"
                    disabled={uploading}
                    onClick={() => removeQueuedFile(idx)}
                    aria-label={`Remove ${file.name}`}
                    className="ml-2 rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-50"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>

            {uploading ? (
              <div className="space-y-1.5 pt-1">
                <div className="flex items-center justify-between text-xs text-slate-700">
                  <span className="flex items-center gap-1.5">
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600" />
                    Uploading...
                  </span>
                  <span className="font-mono">{progress}%</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full rounded-full bg-indigo-600 transition-all duration-150"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            ) : null}

            <div className="flex justify-end pt-1">
              <button
                type="button"
                disabled={uploading}
                onClick={handleUpload}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
              >
                <UploadCloud className="h-3.5 w-3.5" />
                {uploading
                  ? "Uploading..."
                  : `Upload ${selectedFiles.length} ${selectedFiles.length === 1 ? "Paper" : "Papers"}`}
              </button>
            </div>
          </div>
        ) : null}

        {errorMessage ? (
          <div className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <div>
              <p className="font-medium">Upload could not be completed</p>
              <p className="mt-0.5 text-rose-700">{errorMessage}</p>
            </div>
          </div>
        ) : null}

        {batchResult ? (
          <div className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="flex items-center gap-1.5 font-medium text-emerald-700">
                <CheckCircle2 className="h-4 w-4" />
                Added {batchResult.total_accepted} of {batchResult.total_received} file(s)
              </span>
              {batchResult.total_rejected > 0 ? (
                <Badge tone="warning">{batchResult.total_rejected} skipped</Badge>
              ) : null}
            </div>

            {batchResult.duplicates.map((dup) => (
              <p key={`${dup.original_filename}-${dup.file_hash}`} className="text-amber-700">
                Already in library: <span className="font-medium">{dup.original_filename}</span>
              </p>
            ))}

            {batchResult.errors.map((err, idx) => (
              <p key={`${err.original_filename}-${idx}`} className="text-rose-700">
                Could not process <span className="font-medium">{err.original_filename}</span>:{" "}
                {err.message}
              </p>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
