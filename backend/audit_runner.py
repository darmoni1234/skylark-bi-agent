import asyncio
from datetime import date
from app.services.agent import BIAgent
from app.services.analytics import (
    analyze_pipeline, analyze_revenue, analyze_delays,
    analyze_sector_performance, generate_leadership_summary
)
from app.utils.helpers import format_currency_inr

async def main():
    agent = BIAgent()
    deals, wos, source_type, d_cols, w_cols = await agent.get_data()
    print("==================================================")
    print("SKYLARK BI AGENT — LIVE ACCURACY AUDIT")
    print("==================================================")
    print(f"Data Source: {source_type}")
    print(f"Total Live Deals Retrieved: {len(deals)}")
    print(f"Total Live Work Orders Retrieved: {len(wos)}")
    print("--------------------------------------------------")

    questions = [
        "How is our pipeline looking this quarter?",
        "Which sector has the highest pipeline value?",
        "How is our energy sector pipeline looking this quarter?",
        "Are there any delayed work orders?",
        "Give me a leadership update."
    ]

    for idx, q in enumerate(questions, 1):
        print(f"\n>>> QUESTION {idx}: \"{q}\"")
        res = await agent.execute_query(q)
        print(f"Sources: Deals={res.sources.deals_used}, Work Orders={res.sources.work_orders_used}")
        print(f"Data Quality Notes: {res.data_quality_notes}")
        print("Answer Content:\n")
        print(res.answer)
        print("\n" + "="*50)

if __name__ == "__main__":
    asyncio.run(main())
