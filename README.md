# Online Judge Python

[![Python Version](https://img.shields.io/badge/python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.2-blue)](https://reactjs.org)
[![Docker](https://img.shields.io/badge/Docker-24.0-blue)](https://docker.com)

Hệ thống chấm bài lập trình Python tự động, tích hợp phát hiện đạo văn mã nguồn bằng Abstract Syntax Tree (AST).

## ✨ Tính năng chính

- 🚀 **Chấm bài tự động** - Thực thi code Python trong môi trường Docker cô lập
- 🔍 **Phát hiện đạo văn** - So sánh cấu trúc code bằng AST, chống đổi tên biến
- 📊 **Dashboard thông minh** - Giao diện cho sinh viên và giảng viên
- ⚡ **Xử lý đồng thời** - Hàng đợi Celery + Redis cho nhiều bài nộp
- 🛡️ **An toàn tuyệt đối** - Giới hạn CPU/RAM, không network, timeout

## 🏗️ Kiến trúc hệ thống
