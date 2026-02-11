#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
腾讯智能体集成模块
将语音识别的文字发送给腾讯智能体并获取回复
"""

import requests
import json
import time
from typing import Optional, Dict, List
import queue
import threading

class TencentAgent:
    """腾讯智能体API封装"""
    
    def __init__(self, 
                 api_key: str = "",
                 api_secret: str = "",
                 agent_type: str = "hunyuan"):
        """
        初始化腾讯智能体
        
        Args:
            api_key: 腾讯云API密钥
            api_secret: 腾讯云API密钥Secret
            agent_type: 智能体类型 "hunyuan"(混元) 或 "dialogflow"(对话流)
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.agent_type = agent_type
        
        # 对话历史（保持上下文）
        self.conversation_history = []
        self.max_history = 10  # 保留最近10轮对话
        
        # 响应队列
        self.response_queue = queue.Queue()
        
        # API端点配置
        self.endpoints = {
            "hunyuan": "https://hunyuan.tencentcloudapi.com/",
            "dialogflow": "https://api.dialogflow.com/v1/query"
        }
        
        print(f"腾讯智能体已初始化: {agent_type}")
    
    def chat(self, user_input: str) -> Optional[str]:
        """
        发送消息给智能体并获取回复
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            智能体回复文本，失败返回None
        """
        if not user_input.strip():
            return None
        
        try:
            if self.agent_type == "hunyuan":
                response = self._chat_hunyuan(user_input)
            elif self.agent_type == "dialogflow":
                response = self._chat_dialogflow(user_input)
            else:
                response = None
            
            # 更新对话历史
            if response:
                self.conversation_history.append({
                    "user": user_input,
                    "assistant": response,
                    "timestamp": time.time()
                })
                
                # 限制历史长度
                if len(self.conversation_history) > self.max_history:
                    self.conversation_history.pop(0)
            
            return response
            
        except Exception as e:
            print(f"智能体调用错误: {e}")
            return None
    
    def _chat_hunyuan(self, user_input: str) -> Optional[str]:
        """
        调用腾讯混元API
        
        文档: https://cloud.tencent.com/document/product/1729
        """
        if not self.api_key or not self.api_secret:
            print("警告: 未配置API密钥，使用模拟回复")
            return self._mock_response(user_input)
        
        # TODO: 实现腾讯混元API调用
        # 需要安装: pip install tencentcloud-sdk-python
        
        try:
            from tencentcloud.common import credential
            from tencentcloud.common.profile.client_profile import ClientProfile
            from tencentcloud.common.profile.http_profile import HttpProfile
            from tencentcloud.hunyuan.v20230901 import hunyuan_client, models
            
            # 实例化认证对象
            cred = credential.Credential(self.api_key, self.api_secret)
            
            # 实例化客户端
            httpProfile = HttpProfile()
            httpProfile.endpoint = "hunyuan.tencentcloudapi.com"
            
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            
            client = hunyuan_client.HunyuanClient(cred, "ap-guangzhou", clientProfile)
            
            # 构建请求
            req = models.ChatCompletionsRequest()
            params = {
                "Model": "hunyuan-lite",  # 或 hunyuan-standard
                "Messages": self._build_messages(user_input),
                "Stream": False
            }
            req.from_json_string(json.dumps(params))
            
            # 发送请求
            resp = client.ChatCompletions(req)
            result = json.loads(resp.to_json_string())
            
            # 提取回复
            if "Choices" in result and len(result["Choices"]) > 0:
                return result["Choices"][0]["Message"]["Content"]
            
            return None
            
        except ImportError:
            print("提示: 安装腾讯云SDK: pip install tencentcloud-sdk-python")
            return self._mock_response(user_input)
        except Exception as e:
            print(f"混元API调用失败: {e}")
            return self._mock_response(user_input)
    
    def _chat_dialogflow(self, user_input: str) -> Optional[str]:
        """
        调用腾讯云对话流API（如果使用）
        """
        # TODO: 实现对话流API调用
        return self._mock_response(user_input)
    
    def _build_messages(self, user_input: str) -> List[Dict]:
        """构建包含历史的消息列表"""
        messages = []
        
        # 添加系统提示（可选）
        messages.append({
            "Role": "system",
            "Content": "你是一个友好的AI助手，正在帮助用户通过语音和手势进行交互。"
        })
        
        # 添加历史对话
        for item in self.conversation_history[-5:]:  # 最近5轮
            messages.append({
                "Role": "user",
                "Content": item["user"]
            })
            messages.append({
                "Role": "assistant",
                "Content": item["assistant"]
            })
        
        # 添加当前输入
        messages.append({
            "Role": "user",
            "Content": user_input
        })
        
        return messages
    
    def _mock_response(self, user_input: str) -> str:
        """
        模拟智能体回复（用于测试）
        实际使用时请配置真实的API密钥
        """
        responses = {
            "你好": "你好！我是智能助手，有什么可以帮助你的吗？",
            "再见": "再见！祝你有美好的一天！",
            "谢谢": "不客气，很高兴能帮到你！",
            "帮助": "我可以回答问题、进行对话。请告诉我你需要什么帮助。"
        }
        
        # 简单的关键词匹配
        for key, value in responses.items():
            if key in user_input:
                return value
        
        # 默认回复
        return f"我听到你说: {user_input}。这是一个模拟回复，请配置API密钥使用真实智能体。"
    
    def chat_async(self, user_input: str):
        """
        异步方式发送消息（不阻塞主线程）
        结果会放入response_queue
        """
        def _async_chat():
            response = self.chat(user_input)
            if response:
                self.response_queue.put({
                    "user_input": user_input,
                    "response": response,
                    "timestamp": time.time()
                })
        
        thread = threading.Thread(target=_async_chat, daemon=True)
        thread.start()
    
    def get_response(self, timeout: float = 0.1) -> Optional[Dict]:
        """
        从队列获取智能体回复
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            {"user_input": str, "response": str, "timestamp": float}
        """
        try:
            return self.response_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def clear_history(self):
        """清除对话历史"""
        self.conversation_history.clear()
        print("对话历史已清除")


# 使用示例
if __name__ == "__main__":
    print("=" * 60)
    print("腾讯智能体测试")
    print("=" * 60)
    
    # 创建智能体实例
    agent = TencentAgent(
        api_key="YOUR_API_KEY",  # 替换为你的API密钥
        api_secret="YOUR_API_SECRET",
        agent_type="hunyuan"
    )
    
    # 测试对话
    test_inputs = [
        "你好",
        "今天天气怎么样",
        "帮我介绍一下Python",
        "谢谢",
        "再见"
    ]
    
    print("\n开始测试对话:")
    print("-" * 60)
    
    for user_input in test_inputs:
        print(f"\n用户: {user_input}")
        response = agent.chat(user_input)
        print(f"助手: {response}")
        time.sleep(1)
    
    print("\n" + "=" * 60)
    print("测试完成")
