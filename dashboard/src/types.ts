export interface Overview {
  total: number;
  universities: number;
  by_university: { university_id: string; university_name: string; region: string; count: number }[];
  by_category: { category: string; label: string; count: number }[];
  by_region: { region: string; count: number }[];
  category_labels: Record<string, string>;
}

export interface RecordItem {
  id: number;
  university_id: string;
  university_name: string;
  region: string | null;
  category: string;
  category_label: string;
  feed_label: string | null;
  title: string;
  url: string;
  published_at: string | null;
  summary: string | null;
  scraped_at: string;
}

export interface RecordsResponse {
  items: RecordItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface UniversityOption {
  id: string;
  name: string;
  region: string | null;
  record_count: number;
}
