import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.models.schemas import (
    ChatRequest, ChatResponse, LeadershipUpdateResponse,
    DataStatusResponse, DataSourcesInfo
)
from app.services.agent import BIAgent
from app.services.analytics import generate_leadership_summary
from app.services.data_cleaner import audit_dataset_quality

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("skylark_bi_backend")

app = FastAPI(
    title="Skylark Drones — Monday.com Business Intelligence Agent API",
    description="Conversational Business Intelligence and Executive Analytics for Deals and Work Orders boards.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Skylark Drones Monday.com BI Agent",
        "monday_configured": bool(settings.MONDAY_API_TOKEN),
        "openai_configured": bool(settings.OPENAI_API_KEY)
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        agent = BIAgent(
            monday_token=request.override_token,
            deals_board_id=request.override_deals_board_id,
            work_orders_board_id=request.override_work_orders_board_id,
            openai_key=request.override_openai_key
        )
        response = await agent.execute_query(request.message)
        return response
    except Exception as e:
        logger.error(f"Error processing chat query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to analyze query: {str(e)}")

@app.get("/api/leadership-update", response_model=LeadershipUpdateResponse)
async def leadership_update_endpoint(
    token: str = None,
    deals_board_id: str = None,
    work_orders_board_id: str = None
):
    try:
        agent = BIAgent(
            monday_token=token,
            deals_board_id=deals_board_id,
            work_orders_board_id=work_orders_board_id
        )
        deals, work_orders, source_type, _, _ = await agent.get_data()
        summary = generate_leadership_summary(deals, work_orders)
        return LeadershipUpdateResponse(
            status="success",
            summary=summary,
            sources=DataSourcesInfo(
                deals_used=len(deals),
                work_orders_used=len(work_orders),
                source_type=source_type
            )
        )
    except Exception as e:
        logger.error(f"Error generating leadership update: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate leadership update: {str(e)}")

@app.get("/api/data-status", response_model=DataStatusResponse)
async def data_status_endpoint(
    token: str = None,
    deals_board_id: str = None,
    work_orders_board_id: str = None
):
    try:
        agent = BIAgent(
            monday_token=token,
            deals_board_id=deals_board_id,
            work_orders_board_id=work_orders_board_id
        )
        deals, work_orders, source_type, deals_cols, wo_cols = await agent.get_data()
        dq_report = audit_dataset_quality(deals, work_orders)
        
        return DataStatusResponse(
            monday_connected=(source_type == "monday.com"),
            source_type=source_type,
            deals_board_id=deals_board_id or settings.DEALS_BOARD_ID or None,
            work_orders_board_id=work_orders_board_id or settings.WORK_ORDERS_BOARD_ID or None,
            deals_count=len(deals),
            work_orders_count=len(work_orders),
            deals_detected_columns=deals_cols,
            work_orders_detected_columns=wo_cols,
            data_quality_report=dq_report
        )
    except Exception as e:
        logger.error(f"Error fetching data status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch data status: {str(e)}")

@app.get("/api/sample-queries")
async def sample_queries():
    return {
        "pipeline": [
            "How is our pipeline looking this quarter?",
            "How is our Renewables sector pipeline looking this quarter?",
            "Which sector has the largest pipeline?",
            "What is our total pipeline value?",
            "Which deals are most likely to close?"
        ],
        "revenue": [
            "How much revenue have we generated?",
            "Which sector generates the most revenue?",
            "What are the largest completed work orders?"
        ],
        "operations": [
            "Are there delayed work orders?",
            "Which projects are at risk?",
            "What is the status of our work orders?",
            "Which customers have the most active work?"
        ],
        "leadership": [
            "Give me a leadership update."
        ]
    }
