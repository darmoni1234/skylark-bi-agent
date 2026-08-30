export interface DataSourcesInfo {
  deals_used: number;
  work_orders_used: number;
  source_type: string;
}

export interface ChatResponse {
  answer: string;
  insights: string[];
  data_quality_notes: string[];
  sources: DataSourcesInfo;
  clarification?: string | null;
  structured_data?: Record<string, any> | null;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'agent';
  content: string;
  timestamp: string;
  responseMeta?: ChatResponse;
  isLoading?: boolean;
  error?: string | null;
}

export interface DataQualityIssue {
  category: string;
  description: string;
  impacted_records_count: number;
  examples: string[];
}

export interface DataQualityReport {
  total_deals: number;
  total_work_orders: number;
  missing_sectors_deals: number;
  missing_values_deals: number;
  missing_dates_deals: number;
  missing_sectors_wo: number;
  missing_dates_wo: number;
  invalid_currency_records: number;
  issues: DataQualityIssue[];
  notes: string[];
}

export interface DataStatusResponse {
  monday_connected: boolean;
  source_type: string;
  deals_board_id: string | null;
  work_orders_board_id: string | null;
  deals_count: number;
  work_orders_count: number;
  deals_detected_columns: string[];
  work_orders_detected_columns: string[];
  data_quality_report: DataQualityReport;
}

export interface ExecutiveSummary {
  headline: string;
  pipeline: {
    total_value: number;
    total_value_formatted: string;
    weighted_value: number;
    weighted_value_formatted: string;
    active_deals_count: number;
    won_deals_count: number;
    top_sector: string;
    top_deals: Array<{
      name: string;
      sector: string;
      value_formatted: string;
      probability: string;
      stage: string;
    }>;
  };
  operations: {
    total_work_orders: number;
    completed: number;
    ongoing: number;
    delayed_count: number;
    delayed_orders: Array<{
      deal_name: string;
      customer_code?: string;
      sector: string;
      execution_status: string;
      probable_end_date?: string;
      days_delayed?: number;
      risk_level: string;
    }>;
  };
  revenue: {
    total_won_contract_value: number;
    won_value_formatted: string;
    total_billed: number;
    billed_formatted: string;
    total_collected: number;
    collected_formatted: string;
    total_receivable: number;
    receivable_formatted: string;
  };
  key_insights: string[];
  risks: string[];
  data_quality_notes: string[];
  generated_at: string;
}

export interface LeadershipUpdateResponse {
  status: string;
  summary: ExecutiveSummary;
  sources: DataSourcesInfo;
}

export interface UserSettings {
  mondayToken: string;
  dealsBoardId: string;
  workOrdersBoardId: string;
  openaiKey: string;
}
