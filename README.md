# CM产线人脸识别打卡系统（MySQL）

## 系统架构说明
- 每路 RTSP 单独进程处理：OpenCV 拉流 → InsightFace 检测/特征 → DeepSort 追踪 → 余弦匹配 → 规则引擎 → MySQL。
- FFmpeg 按小时分片写入 H.264 文件，视频按日期/工位存储。
- Celery 周期任务处理：超时锁定、打卡提醒、存储清理。
- WebSocket 推送工位状态更新到 Vue3 工业风 UI。
- 可选活体检测接口（HTTP 调用，失败默认拒绝）。

## 目录结构
```
.
├─ backend/
│  ├─ app/
│  │  ├─ api/
│  │  ├─ core/
│  │  ├─ db/
│  │  ├─ schemas/
│  │  ├─ services/
│  │  ├─ tasks/
│  │  └─ main.py
│  └─ scripts/
├─ frontend/
│  ├─ src/
│  │  ├─ components/
│  │  ├─ pages/
│  │  └─ services/
│  └─ Dockerfile
├─ docs/
│  ├─ deployment.md
│  ├─ local_run.md
│  ├─ performance.md
│  ├─ gpu_load.md
│  └─ schema.sql
├─ docker-compose.yml
├─ Dockerfile
├─ requirements.txt
├─ .env
└─ .env.example
```

## 启动步骤（Docker一键）
1) 安装 Docker 与 Docker Compose（Ubuntu 22.04）。
2) 在项目根目录执行：
```
docker compose up -d --build
```
3) 首次启动会自动初始化数据库与管理员账号。
4) 前端访问：`http://localhost:5173`
5) 后端 API：`http://localhost:8000/api/v1`

## 本地运行（不使用 Docker）
适用于 Docker Hub 网络不稳定场景，默认使用 SQLite 本地库。

前置要求：Python 3.10 / 3.11 / 3.12（不建议 3.13）。

1) 进入项目目录并执行一键脚本（会创建 `.venv`、安装依赖、初始化数据库并拉起前后端）：
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_local.ps1
```

2) 首次安装依赖后，后续可跳过安装：
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_local.ps1 -SkipInstall
```

3) 访问地址：
- 前端：`http://localhost:5173`
- 后端 API：`http://localhost:8000/api/v1`

说明：
- 本地模式默认数据库：`sqlite:///./data/sqlite/faceclock.db`
- 视频存储目录：`./data/video`
- 如需手动配置，可参考 `.env.local.example`

如果你当前是 Python 3.13，可先创建 conda 环境：
```powershell
conda create -n faceclock python=3.10 -y
conda activate faceclock
```
`run_local.ps1` 会自动重建不兼容版本的 `.venv`。

## 12 路模拟流控制（本地演示）
后端和前端启动后，可用下面脚本打开一个 12 路控制面板（每路支持 Start/Stop 和 Flash Face）：

```powershell
.\.venv\Scripts\python .\backend\scripts\sim_controller.py
```

说明：
- 脚本会自动调用 `/api/v1/sim/bootstrap` 创建 `SIM-01` 到 `SIM-12` 工位。
- 点击 `Flash Face` 会写入一条模拟打卡日志，并推送到 Live Monitor（`last_checkin_time` 会更新）。
- 如需先做连通性自检：`.\.venv\Scripts\python .\backend\scripts\sim_controller.py --check-only`

## 运营配置（人员 / 人脸 / RTSP / 存储）
在前端 `Admin` 页可直接完成：
- 人员信息录入：单条新增或批量导入（`name,employee_id,password,role,status`）
- 人脸绑定：上传人脸图片（`/api/v1/users/{id}/face-image`）
- RTSP 配置：单条新增、批量导入，或按 N 路自动生成（支持 `{n}` / `{nn}` 占位符）
- 存储配置：视频路径、保留天数、分片秒数、抓拍开关（`/api/v1/storage/`）

示例（N 路模板）：
- 名称前缀：`LINE-A`
- URL 模板：`rtsp://10.0.0.{n}:554/stream1`
- N：`16`

默认管理员：
- 账号：admin
- 密码：admin123

## 人脸录入（上传图片自动提取 embedding）
接口：`POST /api/v1/users/{user_id}/face-image`（multipart/form-data）

示例：
```
curl -X POST "http://localhost:8000/api/v1/users/1/face-image" \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@/path/to/face.jpg"
```

## 活体检测接口对接
在 `.env` 中开启并配置：
```
LIVENESS_ENABLED=true
LIVENESS_URL=http://<liveness-service>/check
LIVENESS_TIMEOUT_SECONDS=5
LIVENESS_SCORE_THRESHOLD=0.5
LIVENESS_FAIL_OPEN=false
```

系统会向活体检测服务发送 JSON：
```
{ "image": "<base64-jpg>" }
```

活体检测服务返回任一格式即可：
```
{ "live": true }
```
或：
```
{ "score": 0.92, "threshold": 0.5 }
```

## 关键接口
- 登录：`POST /api/v1/auth/login`
- 工位管理：`/api/v1/stations`
- 打卡日志：`/api/v1/checkins`
- 规则配置：`/api/v1/rules`
- 告警：`/api/v1/alerts`

更多细节参见 `docs/`。
