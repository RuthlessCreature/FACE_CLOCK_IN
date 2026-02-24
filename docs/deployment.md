# 部署步骤（Ubuntu 22.04）

1) 一键启动（首次）
```
docker compose up -d --build
```

2) 查看初始化日志
```
docker compose logs -f init
```

3) 常用访问
- 前端：http://localhost:5173
- 后端 API：http://localhost:8000/api/v1

说明：
- 数据库与表由 `init` 服务自动创建。
- 管理员默认账号：admin / admin123（可在 .env 修改）。
- RTSP 地址通过 `/api/v1/stations` 录入。
