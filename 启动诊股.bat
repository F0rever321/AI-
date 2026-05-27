@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动 AI 诊股模型...
echo.
echo 网站地址: http://localhost:8501
echo 关闭此窗口即停止服务
echo.
streamlit run src/dashboard.py --server.port 8501 --server.headless true --browser.gatherUsageStats false
pause
