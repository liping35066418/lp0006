#!/usr/bin/env python3
import sys
import uvicorn
from app.config import config


def main():
    host = config["server"]["host"]
    port = config["server"]["port"]
    print("=" * 60)
    print("  私人影吧经营分析服务")
    print(f"  监听地址: http://{host}:{port}")
    print(f"  API文档:  http://{host}:{port}/docs")
    print("=" * 60)
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
