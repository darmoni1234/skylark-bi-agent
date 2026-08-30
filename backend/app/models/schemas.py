from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import date, datetime

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    override_token: Optional[str] = None
    override_deals_board_id: Optional[str] = None
    override_work_orders_board_id: Optional[str] = None
    override_openai_key: Optional[str] = None

class DataSourcesInfo(BaseModel):
    deals_used: int = 0
    work_orders_used: int = 0
    source_type: str = "monday.com"

class ChatResponse(BaseModel):
    answer: str
    insights: List[str] = Field(default_factory=list)
    data_quality_notes: List[str] = Field(default_factory=list)
    sources: DataSourcesInfo = Field(default_factory=DataSourcesInfo)
    clarification: Optional[str] = None
    structured_data: Optional[Dict[str, Any]] = None

class DataQualityIssue(BaseModel):
    category: str
    description: str
    impacted_records_count: int
    examples: List[str] = Field(default_factory=list)

class DataQualityReport(BaseModel):
    total_deals: int = 0
    total_work_orders: int = 0
    missing_sectors_deals: int = 0
    missing_values_deals: int = 0
    missing_dates_deals: int = 0
    missing_sectors_wo: int = 0
    missing_dates_wo: int = 0
    invalid_currency_records: int = 0
    issues: List[DataQualityIssue] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)

class DealRecord(BaseModel):
    id: str
    name: str
    owner_code: Optional[str] = None
    client_code: Optional[str] = None
    deal_status: Optional[str] = None
    close_date: Optional[str] = None
    closure_probability: Optional[str] = None
    deal_value: Optional[float] = None
    tentative_close_date: Optional[str] = None
    deal_stage: Optional[str] = None
    product_deal: Optional[str] = None
    sector: Optional[str] = None
    created_date: Optional[str] = None
    raw_values: Dict[str, Any] = Field(default_factory=dict)

class WorkOrderRecord(BaseModel):
    id: str
    deal_name: str
    customer_code: Optional[str] = None
    serial_no: Optional[str] = None
    nature_of_work: Optional[str] = None
    last_executed_month: Optional[str] = None
    execution_status: Optional[str] = None
    data_delivery_date: Optional[str] = None
    po_date: Optional[str] = None
    doc_type: Optional[str] = None
    probable_start_date: Optional[str] = None
    probable_end_date: Optional[str] = None
    owner_code: Optional[str] = None
    sector: Optional[str] = None
    type_of_work: Optional[str] = None
    software_platform: Optional[str] = None
    last_invoice_date: Optional[str] = None
    latest_invoice_no: Optional[str] = None
    amount_excl_gst: Optional[float] = None
    amount_incl_gst: Optional[float] = None
    billed_value_excl_gst: Optional[float] = None
    billed_value_incl_gst: Optional[float] = None
    collected_amount_incl_gst: Optional[float] = None
    amount_receivable: Optional[float] = None
    is_ar_priority: bool = False
    quantity_by_ops: Optional[str] = None
    quantity_as_per_po: Optional[str] = None
    quantity_billed: Optional[float] = None
    balance_quantity: Optional[float] = None
    invoice_status: Optional[str] = None
    billing_status: Optional[str] = None
    wo_status_billed: Optional[str] = None
    raw_values: Dict[str, Any] = Field(default_factory=dict)

class SectorPipelineMetric(BaseModel):
    sector: str
    total_value: float
    deal_count: int
    weighted_value: float
    high_prob_value: float

class StagePipelineMetric(BaseModel):
    stage: str
    total_value: float
    deal_count: int

class PipelineSummary(BaseModel):
    total_pipeline_value: float
    weighted_pipeline_value: float
    active_deals_count: int
    won_deals_count: int
    won_deals_value: float
    lost_deals_count: int
    sector_breakdown: List[SectorPipelineMetric] = Field(default_factory=list)
    stage_breakdown: List[StagePipelineMetric] = Field(default_factory=list)
    top_deals: List[Dict[str, Any]] = Field(default_factory=list)
    timeframe_applied: Optional[str] = None
    data_quality_notes: List[str] = Field(default_factory=list)

class DelayedWorkOrder(BaseModel):
    deal_name: str
    serial_no: Optional[str] = None
    customer_code: Optional[str] = None
    sector: Optional[str] = None
    execution_status: str
    probable_end_date: Optional[str] = None
    amount_excl_gst: Optional[float] = None
    days_delayed: Optional[int] = None
    risk_level: str = "Medium"

class DelayAnalysisResult(BaseModel):
    total_work_orders: int
    delayed_count: int
    delayed_work_orders: List[DelayedWorkOrder] = Field(default_factory=list)
    missing_due_date_count: int
    notes: List[str] = Field(default_factory=list)

class ExecutiveSummary(BaseModel):
    headline: str
    pipeline: Dict[str, Any]
    operations: Dict[str, Any]
    revenue: Dict[str, Any]
    key_insights: List[str]
    risks: List[str]
    data_quality_notes: List[str]
    generated_at: str

class LeadershipUpdateResponse(BaseModel):
    status: str = "success"
    summary: ExecutiveSummary
    sources: DataSourcesInfo

class DataStatusResponse(BaseModel):
    monday_connected: bool
    source_type: str
    deals_board_id: Optional[str]
    work_orders_board_id: Optional[str]
    deals_count: int
    work_orders_count: int
    deals_detected_columns: List[str]
    work_orders_detected_columns: List[str]
    data_quality_report: DataQualityReport
