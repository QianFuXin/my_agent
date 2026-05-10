# my_agent

The agent that best suits you

## Authentication

The web UI is protected by JWT-based authentication. Default credentials:

- **Username:** `admin`
- **Password:** `admin123`

Override via environment variables: `AUTH_USERNAME`, `AUTH_PASSWORD`, `JWT_SECRET`.

## start subagent

```shell
uv run uvicorn summary_server:app --port 2023
uv run uvicorn research_server:app --port 2024
```

## run

```shell
# 设置GOOGLE_API_KEY、TAVILY_API_KEY环境变量
uv run main.py
```

访问 `http://127.0.0.1:8002` 后会跳转到登录页面，输入账号密码后进入对话界面。

## update requirements

```shell
uv export --format requirements-txt --no-dev --no-hashes -o requirements.txt
docker build -t my_agent .
docker run -d -n my_agent_case -p 8002:8002  my_agent
```
