#!/usr/bin/env python3
"""
Kick.com API Server - Main Entry Point
"""
import uvicorn


if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=3030)
