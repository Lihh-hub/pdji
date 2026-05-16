# PDJI

`PDJI` 是一个简化版的大疆智图风格无人机点云处理系统，目标是先打通：

1. 无人机影像导入
2. ODM 点云重建
3. 2D 标注解析
4. 2D -> 3D 映射与多视角投票分割
5. 地面拟合与 Cut/Fill 体积估算
6. Web 点云可视化

当前阶段已完成：

- 阶段 A：前后端分离项目骨架
- 阶段 B：ODM 任务接口与已有结果加载

## 目录结构

```text
pdji/
├── images/                  # 原始无人机照片
├── labels/                  # LabelMe 多边形标注
├── backend/                 # FastAPI 后端
├── frontend/                # React + Vite 前端
├── scripts/                 # 启动与辅助脚本
├── docs/                    # 调研与设计文档
├── data/odm_projects/       # ODM 输出工程目录
└── artifacts/               # 算法产物与缓存
```

## 后端启动

1. 激活或直接使用 `pdji` 环境
2. 安装依赖：

```powershell
D:\Software\anaconda3\envs\pdji\python.exe -m pip install -r backend\requirements.txt
```

3. 启动后端：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
```

4. 验证：

- 打开 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- 或访问 [http://127.0.0.1:8000/api/system/health](http://127.0.0.1:8000/api/system/health)

## 前端启动

需要本机可用的 `node` + `npm`。

```powershell
cd f:
cd F:\PythonProject\pdji\frontend
cd frontend
npm install
npm run dev
```

如果当前终端找不到 `npm`，请先安装或修复系统 Node.js 环境。前端源码和配置已就位，可以直接安装依赖后运行。

## 文档

- 大疆智图调研与取舍：[docs/dji_terra_research.md](/F:/PythonProject/pdji/docs/dji_terra_research.md)
- Codex 项目提示词：[CODEX_PROJECT_PROMPT.md](/F:/PythonProject/pdji/CODEX_PROJECT_PROMPT.md)

## 已实现 API

- `GET /api/system/health`
- `GET /api/system/workspace`
- `GET /api/labels/summary`
- `GET /api/labels/annotation`
- `GET /api/odm/status`
- `GET /api/odm/projects`
- `POST /api/odm/run`
- `POST /api/odm/load`
- `GET /api/analysis/pointcloud/preview`
- `POST /api/analysis/segmentation/run`
