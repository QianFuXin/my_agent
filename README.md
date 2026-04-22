# my_agent

The agent that best suits you

## 使用

```shell
curl -N -X POST http://localhost:8000/api/agent/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "你好，请介绍一下你自己"}'
```