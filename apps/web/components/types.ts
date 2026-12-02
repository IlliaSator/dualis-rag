export interface Citation {
  citation_id: string;
  evidence_id: string;
  doc_id: string;
  doc_version: string;
  section_path: string[];
  quote: string;
  page?: number | null;
  source_uri: string;
}

export interface Conflict {
  conflict_id: string;
  type: string;
  left_handbook: string;
  right_handbook: string;
  left_value: string;
  right_value: string;
  predicate: string;
}

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  decision: {
    action: string;
    grade: string;
    reason: string;
    conflict_ids: string[];
  };
  locale: string;
  degraded: boolean;
  trace: Record<string, unknown>;
}