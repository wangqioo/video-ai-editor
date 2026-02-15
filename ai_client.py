"""
AI 客户端配置 - 支持多个 AI 提供商
"""
import os
from dataclasses import dataclass
from typing import Optional
from pathlib import Path


@dataclass
class AIProvider:
    """AI 提供商配置"""
    name: str
    api_key: str
    api_url: str
    model: str
    enabled: bool = True


class AIConfig:
    """AI 配置管理"""
    
    # ============ 智谱 AI 配置 ============
    ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "787be76d318e48f58b8042132e1c105f.3jTrnqGNcouTqOX2")
    ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4"
    ZHIPU_MODEL_VISION = "glm-4v"  # 视觉推理模型
    ZHIPU_MODEL_TTS = "glm-tts"  # TTS 模型
    ZHIPU_MODEL_OCR = "glm-ocr"  # OCR 模型
    
    # ============ MiniMax 配置（预留） ============
    MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY", "")
    MINIMAX_API_URL = "https://api.minimax.chat/v1"
    
    # ============ 默认配置 ============
    DEFAULT_AI_PROVIDER = os.getenv("DEFAULT_AI_PROVIDER", "zhipu")  # zhipu, minimax
    
    # 模型配置
    VISION_MODEL = None
    TTS_MODEL = None
    OCR_MODEL = None
    VIDEO_GENERATION_MODEL = None
    
    @classmethod
    def init_models(cls):
        """初始化模型配置"""
        provider = cls.DEFAULT_AI_PROVIDER.lower()
        
        if provider == "zhipu":
            # 使用智谱 AI
            cls.VISION_MODEL = cls.ZHIPU_MODEL_VISION
            cls.TTS_MODEL = cls.ZHIPU_MODEL_TTS
            cls.OCR_MODEL = cls.ZHIPU_MODEL_OCR
            print(f"✅ 使用智谱 AI - 视觉: {cls.VISION_MODEL}, TTS: {cls.TTS_MODEL}, OCR: {cls.OCR_MODEL}")
        elif provider == "minimax":
            # 使用 MiniMax
            # MiniMax 的模型名称需要从文档获取
            cls.VISION_MODEL = "minimax-vision"  # 临时占位
            cls.TTS_MODEL = "minimax-tts"  # 临时占位
            cls.OCR_MODEL = "minimax-ocr"  # 临时占位
            print(f"✅ 使用 MiniMax - 视觉: {cls.VISION_MODEL}, TTS: {cls.TTS_MODEL}, OCR: {cls.OCR_MODEL}")
        else:
            print(f"⚠️ 未知的 AI 提供商: {provider}，使用默认智谱")
            cls.init_models()
    
    @classmethod
    def get_api_headers(cls, provider: str = None):
        """获取 API 请求头"""
        provider = provider or cls.DEFAULT_AI_PROVIDER
        
        if provider == "zhipu":
            return {
                "Authorization": f"Bearer {cls.ZHIPU_API_KEY}",
                "Content-Type": "application/json"
            }
        elif provider == "minimax":
            return {
                "Authorization": f"Bearer {cls.MINIMAX_API_KEY}",
                "Content-Type": "application/json"
            }
        else:
            # 默认用智谱
            return {
                "Authorization": f"Bearer {cls.ZHIPU_API_KEY}",
                "Content-Type": "application/json"
            }
    
    @classmethod
    def get_api_url(cls, endpoint: str, provider: str = None):
        """获取 API 完整 URL"""
        provider = provider or cls.DEFAULT_AI_PROVIDER
        
        if provider == "zhipu":
            return f"{cls.ZHIPU_API_URL}/{endpoint}"
        elif provider == "minimax":
            return f"{cls.MINIMAX_API_URL}/{endpoint}"
        else:
            # 默认用智谱
            return f"{cls.ZHIPU_API_URL}/{endpoint}"


# 初始化模型配置
AIConfig.init_models()


if __name__ == "__main__":
    print("=" * 60)
    print("🔧 AI 配置检查")
    print("=" * 60)
    print(f"默认提供商: {AIConfig.DEFAULT_AI_PROVIDER}")
    print(f"视觉模型: {AIConfig.VISION_MODEL}")
    print(f"TTS 模型: {AIConfig.TTS_MODEL}")
    print(f"OCR 模型: {AIConfig.OCR_MODEL}")
    print("=" * 60)
