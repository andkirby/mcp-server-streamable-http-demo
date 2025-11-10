# MCP HTTP Server

Simple MCP server with FastAPI and HTTP transport for AI assistants.

## Quick Start

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --reload
```

## Testing

### MCP Inspector CLI

```bash
# List tools
timeout 10 npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --method tools/list

# Call hello tool
timeout 10 npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --method tools/call --tool-name hello --tool-arg name=FooBar --log-level debug
```

### curl

```bash
# List tools
curl -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' http://localhost:8000/mcp

# Call hello tool
curl -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"hello","arguments":{"name":"World"}}}' http://localhost:8000/mcp

# Health check
curl http://localhost:8000/health
```

## API

- `POST /mcp` - JSON-RPC 2.0 endpoint (tools/list, tools/call, initialize, logging/setLevel)
- `GET /health` - Health check

## Dependencies

- FastAPI >= 0.104.0
- Uvicorn >= 0.24.0
- Python 3.8+