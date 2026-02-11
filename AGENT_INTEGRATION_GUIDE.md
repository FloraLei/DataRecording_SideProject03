# 腾讯智能体集成指南

本文档介绍如何将语音识别结果接入腾讯智能体（如腾讯混元）。

## 🎯 功能概述

系统支持以下工作流程：

```
1. 用户说话 → 语音识别 → 文字
2. 文字 → 腾讯智能体 → AI回复
3. AI回复 → 显示在屏幕 / 语音播报（可选）
```

## 📦 文件说明

- **`tencent_agent.py`**: 腾讯智能体API封装模块
- **`main_with_agent.py`**: 集成智能体的主程序
- 本文档：集成指南

## 🚀 快速开始

### 步骤1: 获取腾讯云API密钥

1. 访问 [腾讯云控制台](https://console.cloud.tencent.com/)
2. 开通腾讯混元服务（或其他智能对话服务）
3. 创建API密钥：
   - 进入"访问管理" → "API密钥管理"
   - 创建密钥，获取 `SecretId` 和 `SecretKey`

### 步骤2: 安装依赖

```bash
source venv/bin/activate

# 安装腾讯云SDK
pip install tencentcloud-sdk-python

# 可选：语音合成（TTS）
pip install pyttsx3  # 离线TTS
# 或
pip install azure-cognitiveservices-speech  # Azure TTS
```

### 步骤3: 配置API密钥

编辑 `tencent_agent.py` 或 `main_with_agent.py`，填入你的密钥：

```python
self.agent = TencentAgent(
    api_key="YOUR_SECRET_ID",      # 替换为你的SecretId
    api_secret="YOUR_SECRET_KEY",  # 替换为你的SecretKey
    agent_type="hunyuan"
)
```

### 步骤4: 运行集成系统

```bash
# 方式1: 使用集成智能体的主程序
python3 main_with_agent.py

# 方式2: 测试智能体模块
python3 tencent_agent.py
```

## 💡 使用说明

### 基本使用

运行 `main_with_agent.py` 后：

1. **说话**: 对着麦克风说话
2. **识别**: 系统自动识别语音为文字
3. **对话**: 智能体自动回复
4. **显示**: 对话历史显示在屏幕下方

**快捷键:**
- `q`: 退出系统
- `c`: 清除对话历史

### 对话示例

```
🗣️ 用户: "今天天气怎么样"
🤖 助手: "抱歉，我无法直接获取实时天气信息。建议您查看天气预报应用或网站获取准确的天气信息。"

🗣️ 用户: "帮我介绍一下Python"
🤖 助手: "Python是一种高级编程语言，以简洁易读的语法著称..."
```

## 🔧 高级配置

### 1. 自定义系统提示词

在 `tencent_agent.py` 中修改 `_build_messages()` 方法：

```python
messages.append({
    "Role": "system",
    "Content": "你是一个友好的AI助手，专门帮助视障人士通过语音和手势进行交互。请用简洁明了的语言回答问题。"
})
```

### 2. 调整对话历史长度

```python
self.max_history = 10  # 保留最近10轮对话
```

### 3. 选择不同的模型

```python
params = {
    "Model": "hunyuan-standard",  # 或 hunyuan-lite, hunyuan-pro
    ...
}
```

### 4. 添加语音合成（TTS）

安装依赖后，在 `main_with_agent.py` 中添加：

```python
import pyttsx3

# 初始化TTS引擎
self.tts_engine = pyttsx3.init()
self.tts_engine.setProperty('rate', 150)  # 语速
self.tts_engine.setProperty('volume', 1.0)  # 音量

# 在获取智能体响应后播报
if agent_result:
    response = agent_result["response"]
    self.tts_engine.say(response)
    self.tts_engine.runAndWait()
```

## 🌐 支持的智能体类型

### 1. 腾讯混元 (推荐)

```python
agent = TencentAgent(
    api_key="YOUR_KEY",
    api_secret="YOUR_SECRET",
    agent_type="hunyuan"
)
```

**特点:**
- ✅ 强大的中文理解能力
- ✅ 支持多轮对话
- ✅ 低延迟响应
- 💰 按token计费

**文档:** https://cloud.tencent.com/document/product/1729

### 2. 其他智能体

可以扩展支持：
- 腾讯云对话流
- ChatGPT API
- 文心一言
- 通义千问

## 📊 API调用示例

### 同步调用

```python
from tencent_agent import TencentAgent

agent = TencentAgent(api_key="...", api_secret="...")

# 发送消息并等待回复
response = agent.chat("你好，请介绍一下你自己")
print(response)
```

### 异步调用

```python
# 异步发送（不阻塞）
agent.chat_async("今天天气怎么样")

# 稍后获取结果
import time
time.sleep(2)
result = agent.get_response()
if result:
    print(result["response"])
```

### 清除对话历史

```python
agent.clear_history()
```

## 🎨 界面显示

运行 `main_with_agent.py` 时的界面布局：

```
┌────────────────────────────────────────┐
│        相机画面 + 手部检测              │
│                                        │
│   🖐️ 关键点                           │
│   距离: 45.2cm                         │
│   角度: ...                            │
│                                        │
├────────────────────────────────────────┤
│  💬 智能对话                           │
├────────────────────────────────────────┤
│  🗣️ 今天天气怎么样                    │
│  🤖 我无法获取实时天气信息...          │
│                                        │
│  🗣️ 帮我介绍一下Python                │
│  🤖 Python是一种高级编程语言...        │
│                                        │
│  💡 说话后，智能助手会自动回复...      │
└────────────────────────────────────────┘
```

## 🔍 故障排除

### 问题1: API调用失败

```
错误: 混元API调用失败: Authentication failed
```

**解决:**
- 检查API密钥是否正确
- 确认腾讯云账户余额充足
- 验证服务是否已开通

### 问题2: 模块导入错误

```
ImportError: No module named 'tencentcloud'
```

**解决:**
```bash
pip install tencentcloud-sdk-python
```

### 问题3: 使用模拟回复

如果未配置API密钥，系统会使用模拟回复进行测试：

```python
def _mock_response(self, user_input: str) -> str:
    """模拟回复（测试用）"""
    return f"我听到你说: {user_input}。这是模拟回复，请配置API密钥。"
```

## 📈 性能优化

### 1. 异步处理

使用 `chat_async()` 避免阻塞主线程：

```python
# 不会阻塞相机画面
agent.chat_async(user_input)
```

### 2. 限制对话历史

```python
self.max_history = 5  # 只保留5轮对话，减少token消耗
```

### 3. 选择合适的模型

- `hunyuan-lite`: 快速响应，适合简单对话
- `hunyuan-standard`: 平衡性能和质量
- `hunyuan-pro`: 最高质量，适合复杂任务

## 🔐 安全建议

1. **不要将API密钥提交到代码仓库**
   ```bash
   # 使用环境变量
   export TENCENT_API_KEY="your_key"
   export TENCENT_API_SECRET="your_secret"
   ```

2. **使用配置文件**
   ```python
   # config_secret.py (添加到 .gitignore)
   TENCENT_API_KEY = "..."
   TENCENT_API_SECRET = "..."
   ```

3. **限制API调用频率**
   ```python
   import time
   
   last_call_time = 0
   min_interval = 1.0  # 最小1秒间隔
   
   if time.time() - last_call_time >= min_interval:
       response = agent.chat(user_input)
       last_call_time = time.time()
   ```

## 🌟 扩展功能

### 1. 多模态输入

将手势信息也发送给智能体：

```python
# 检测到特定手势时触发对话
if hand_gesture == "thumbs_up":
    agent.chat("用户比了个赞")
```

### 2. 情感分析

根据语音情感调整回复风格：

```python
# 使用情感识别API
emotion = detect_emotion(audio)
if emotion == "sad":
    system_prompt = "用户情绪低落，请给予鼓励和支持"
```

### 3. 多语言支持

```python
# 自动检测语言
detected_language = detect_language(user_input)
agent.set_language(detected_language)
```

## 📚 相关资源

- [腾讯混元API文档](https://cloud.tencent.com/document/product/1729)
- [腾讯云SDK Python](https://github.com/TencentCloud/tencentcloud-sdk-python)
- [语音识别服务](https://cloud.tencent.com/product/asr)
- [语音合成服务](https://cloud.tencent.com/product/tts)

## 💬 反馈与支持

如有问题或建议，请参考：
- 系统日志：查看详细错误信息
- API文档：了解更多API功能
- 社区论坛：与其他开发者交流

---

**祝您使用愉快！** 🎉
