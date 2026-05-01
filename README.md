# my_agent

The agent that best suits you

## run

```shell
# 设置GOOGLE_API_KEY、TAVILY_API_KEY环境变量
uv run main.py
```

## update requirements

```shell
uv export --format requirements-txt --no-dev --no-hashes -o requirements.txt
docker build -t my_agent .
docker run -d -n my_agent_case -p 8002:8002  my_agentß
```
