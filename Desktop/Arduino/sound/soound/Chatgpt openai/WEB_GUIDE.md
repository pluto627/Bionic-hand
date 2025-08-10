# 🌐 GPT-OSS 20B Web界面使用指南

## 🎉 功能特性

### ✅ 已实现功能
- **🤖 AI对话**: 与GPT-OSS 20B模型进行智能对话
- **🔍 联网搜索**: 实时搜索相关信息并整合到回答中
- **📎 文件上传**: 支持图片、文本、PDF等文件上传
- **📱 响应式设计**: 支持桌面和移动设备
- **⚡ 实时交互**: 类似Claude的流畅对话体验

### 🎨 界面特色
- **现代化设计**: 渐变背景、毛玻璃效果
- **直观操作**: 简洁的工具栏和输入区域
- **实时反馈**: 加载动画和状态提示
- **搜索结果**: 侧边栏显示相关搜索结果

## 🚀 快速开始

### 方法1: 使用启动脚本（推荐）
```bash
./start_web.sh
```

### 方法2: 手动启动
```bash
# 1. 激活虚拟环境
source venv/bin/activate

# 2. 启动Web服务器
python server.py
```

### 3. 访问界面
打开浏览器访问: **http://localhost:8080**

## 📖 使用说明

### 基本对话
1. 在输入框中输入你的问题
2. 点击"发送"按钮或按Enter键
3. 等待AI生成回复（通常20-30秒）

### 联网搜索功能
1. 点击"🔍 联网搜索"按钮启用搜索
2. 按钮变为"🔍 搜索已启用"表示已激活
3. 发送问题时会自动搜索相关信息
4. 搜索结果会显示在右侧边栏

### 文件上传功能
1. 点击"📎 上传文件"按钮
2. 选择要上传的文件（支持图片、文本、PDF等）
3. 文件预览会显示在输入框上方
4. 发送消息时文件信息会包含在请求中
5. 点击"删除"按钮可以移除文件

## 🔧 高级功能

### API接口
- **聊天API**: `POST /api/chat`
- **搜索API**: `POST /api/search`
- **状态检查**: `GET /api/status`
- **文件上传**: `POST /api/upload`

### 配置选项
在 `server.py` 中可以修改以下配置：
```python
OLLAMA_HOST = "http://localhost:11434"  # Ollama服务地址
SEARCH_API_KEY = "your_search_api_key"  # 搜索API密钥
```

## 🛠️ 自定义搜索

### 集成真实搜索API

#### Google Custom Search
1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建项目并启用Custom Search API
3. 获取API密钥和搜索引擎ID
4. 在 `server.py` 中更新配置：
```python
SEARCH_API_KEY = "your_google_api_key"
SEARCH_ENGINE_ID = "your_search_engine_id"
```

#### Bing Search API
1. 访问 [Microsoft Azure](https://azure.microsoft.com/)
2. 创建Bing Search资源
3. 获取API密钥
4. 在 `server.py` 中更新配置：
```python
BING_API_KEY = "your_bing_api_key"
```

## 📱 移动端支持

Web界面完全支持移动设备：
- 响应式布局自动适配屏幕大小
- 触摸友好的按钮和输入区域
- 优化的移动端交互体验

## 🔍 故障排除

### 常见问题

#### 1. 服务器无法启动
```bash
# 检查端口是否被占用
lsof -i :8080

# 检查Python环境
python --version
pip list | grep flask
```

#### 2. Ollama连接失败
```bash
# 检查Ollama服务状态
curl http://localhost:11434/api/tags

# 重启Ollama服务
pkill ollama
ollama serve
```

#### 3. 模型未找到
```bash
# 检查可用模型
ollama list

# 重新下载模型
ollama pull gpt-oss:20b
```

#### 4. 搜索功能不工作
- 检查网络连接
- 确认API密钥配置正确
- 查看浏览器控制台错误信息

### 性能优化

#### 内存优化
```bash
# 清理系统缓存
sudo purge

# 监控内存使用
top -l 1 | grep "ollama"
```

#### 响应速度优化
- 确保有足够的可用内存（建议>20GB）
- 避免同时运行多个大型应用
- 定期重启Ollama服务

## 📊 系统要求

### 硬件要求
- **内存**: 至少20GB可用内存
- **存储**: 至少50GB可用空间
- **网络**: 稳定的互联网连接（用于搜索功能）

### 软件要求
- **操作系统**: macOS 14.0+
- **Python**: 3.9+
- **Ollama**: 最新版本
- **浏览器**: Chrome, Safari, Firefox等现代浏览器

## 🎯 使用场景

### 1. 学习助手
- 概念解释和知识问答
- 编程问题解决
- 学术研究辅助

### 2. 创意伙伴
- 写作和内容创作
- 头脑风暴和创意生成
- 故事和剧本创作

### 3. 技术顾问
- 代码审查和优化
- 技术问题诊断
- 最佳实践建议

### 4. 信息搜索
- 实时信息查询
- 多源信息整合
- 深度分析报告

## 🔮 未来计划

### 即将推出的功能
- [ ] 语音输入和输出
- [ ] 多语言支持增强
- [ ] 对话历史保存
- [ ] 个性化设置
- [ ] 插件系统

### 技术改进
- [ ] 流式响应
- [ ] 更好的错误处理
- [ ] 性能优化
- [ ] 安全性增强

## 📞 技术支持

如果遇到问题，可以：
1. 查看浏览器控制台错误信息
2. 检查服务器日志
3. 参考故障排除部分
4. 提交Issue到项目仓库

## 🎉 总结

恭喜你成功部署了GPT-OSS 20B Web界面！

### 你的优势
- **完整的Web界面**: 类似Claude的用户体验
- **强大的AI模型**: GPT-OSS 20B的智能对话能力
- **联网搜索**: 实时信息获取和整合
- **文件处理**: 支持多种文件格式
- **响应式设计**: 完美适配各种设备

现在你可以享受一个功能完整、界面美观的AI助手了！🚀 