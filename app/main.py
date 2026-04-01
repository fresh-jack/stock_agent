from fastapi import FastAPI, Request, Body
from app.logger.logger import log_info, log_error, get_trace_id
from app.config import settings
import time
from datetime import date
from app.repository.stock_repository import stock_repository
from app.services.stock_service import stock_service
from app.schemas.response import TAAnalysisResult
from app.services.stock_analysis_agent_service import get_stock_analysis_agent_service
from app.services.stock_agent_tool_service import create_stock_analysis_agent

app = FastAPI(title="Stock Agent API")


@app.middleware("http")
async def add_trace_middleware(request: Request, call_next):
    trace_id = get_trace_id()
    start_time = time.time()

    try:
        response = await call_next(request)

        latency = int((time.time() - start_time) * 1000)

        log_info(
            message="request_completed",
            trace_id=trace_id,
            path=request.url.path,
            method=request.method,
            status_code=response.status_code,
            latency_ms=latency
        )

        return response

    except Exception as e:
        log_error(
            message="request_failed",
            trace_id=trace_id,
            error=str(e)
        )
        raise e


@app.get("/health")
def health_check():
    log_info(
        message="health_check_called",
        env=settings.APP_ENV
    )
    return {"status": "ok", "env": settings.APP_ENV}
@app.get("/test-db")
def test_db():

    test_data = [
        {
            "trade_date": date(2024, 1, 1),
            "open": 10,
            "high": 12,
            "low": 9,
            "close": 11,
            "volume": 100000,
            "amount": 1100000
        }
    ]

    stock_repository.insert_kline_batch("000001", test_data)

    data = stock_repository.get_kline_last_n_days("000001", 5)

    return {"data": data}

@app.get("/test-kline/{stock_code}")
def test_kline(stock_code: str):
    data = stock_service.get_recent_kline(stock_code)
    return {"count": len(data), "data": data}

@app.get("/ta-analysis/{stock_code}", response_model=TAAnalysisResult)
def get_technical_analysis(stock_code: str, days: int = 60):
    """
    技术指标分析接口
    
    返回：
    - MA5/MA10/MA20 均线
    - VOL5 成交量均线
    - MACD（快线、慢线、柱状图）
    - RSI(6) 相对强弱指标
    - K 线形态识别（吞没、十字星、锤子线等）
    - 趋势判断（看涨/看跌/中性）
    - 信号强度（强/中等/弱）
    """
    result = stock_service.analyze_technical_indicators(stock_code, days)
    return result

@app.get("/agent/analyze/{stock_code}")
def agent_analyze(stock_code: str, days: int = 60):
    """
    智能体完整分析接口
    
    使用 LangGraph 智能体流程，包含：
    1. 数据收集
    2. 技术分析
    3. 形态识别
    4. LLM 解读（支持豆包、OpenAI、Anthropic 等）
    5. 报告生成
    
    返回完整的投资分析报告
    """
    # 配置 LLM 提供者（使用 OpenAI 兼容接口调用火山引擎豆包）
    llm_config = {
        "provider_type": "openai",  # 使用 OpenAI 兼容接口
        "api_key": settings.OPENAI_API_KEY,
        "model_name": settings.OPENAI_MODEL,
        "base_url": settings.OPENAI_BASE_URL
    }
    
    # 获取服务实例
    agent_service = get_stock_analysis_agent_service(llm_config)
    
    report = agent_service.analyze(stock_code, days)
    return report

@app.post("/agent/chat")
def agent_chat(
    query: str = Body(..., description="用户问题", embed=True),
    stock_code: str = Body(None, description="股票代码", embed=True)
):
    """
    智能体聊天接口（多工具 Agent）
    
    LLM 会根据问题自主选择调用工具：
    - get_kline: 获取 K 线数据
    - get_basic_info: 获取基本信息
    - calculate_indicator: 计算技术指标
    
    Args:
        query (str): 用户问题
        stock_code (str, optional): 股票代码
    
    Returns:
        dict: AI 回答和使用工具的详情
    
    Example:
        POST /agent/chat
        {
            "query": "当前价格是多少？帮我分析一下技术指标",
            "stock_code": "688195"
        }
    """
    # 配置 LLM 提供者
    llm_config = {
        "provider_type": "openai",
        "api_key": settings.OPENAI_API_KEY,
        "model_name": settings.OPENAI_MODEL,
        "base_url": settings.OPENAI_BASE_URL
    }
    
    # 创建智能体
    agent = create_stock_analysis_agent(llm_config)
    
    # 执行分析
    result = agent.analyze(query, stock_code)
    
    return result