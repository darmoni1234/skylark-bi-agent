import pytest
from app.services.agent import BIAgent

@pytest.mark.asyncio
async def test_agent_pipeline_query():
    agent = BIAgent()
    response = await agent.execute_query("How is our pipeline looking this quarter?")
    assert response.answer is not None
    assert len(response.insights) > 0
    assert response.sources.deals_used > 0
    assert "pipeline" in response.answer.lower()

@pytest.mark.asyncio
async def test_agent_sector_pipeline_query():
    agent = BIAgent()
    response = await agent.execute_query("How is our Mining sector pipeline looking?")
    assert "Mining" in response.answer or "mining" in response.answer.lower()

@pytest.mark.asyncio
async def test_agent_delays_query():
    agent = BIAgent()
    response = await agent.execute_query("Are there any delayed work orders?")
    assert response.answer is not None
    assert response.sources.work_orders_used > 0

@pytest.mark.asyncio
async def test_agent_leadership_update():
    agent = BIAgent()
    response = await agent.execute_query("Give me a leadership update.")
    assert "Leadership" in response.answer or "Executive" in response.answer
    assert len(response.insights) >= 3

@pytest.mark.asyncio
async def test_agent_ambiguous_pipeline():
    agent = BIAgent()
    response = await agent.execute_query("How is our pipeline?")
    assert response.clarification is not None
