# Kick.com Data API

A modular FastAPI service that provides viewer and follower counts for Kick.com channels using web scraping with anti-detection measures and Redis caching.

## 🚀 Features

- **Modular Architecture**: Clean separation of concerns with dedicated modules for scraping, caching, and API
- **Redis Caching**: Efficient caching with configurable TTL to reduce load on Kick.com
- **Anti-Detection**: Advanced browser fingerprinting bypass techniques
- **FastAPI**: Modern, fast web framework with automatic OpenAPI documentation
- **Docker Support**: Containerized deployment with Docker Compose
- **Health Monitoring**: Cache statistics and health endpoints

## 📁 Project Structure

```
kick-api/
├── api/                    # FastAPI application
│   ├── __init__.py
│   └── main.py            # Main API endpoints
├── cache/                  # Redis caching functionality
│   ├── __init__.py
│   └── redis_cache.py     # Redis cache implementation
├── config/                 # Configuration settings
│   ├── __init__.py
│   └── settings.py        # Application settings
├── core/                   # Core models and utilities
│   ├── __init__.py
│   └── models.py          # Pydantic models
├── scraper/                # Web scraping logic
│   ├── __init__.py
│   └── kick_scraper.py    # Playwright scraper
├── env.example           # Environment variables template
├── .gitignore            # Git ignore rules
├── docker-compose.yml     # Docker Compose configuration
├── Dockerfile            # Docker build configuration
├── main.py               # Application entry point
├── requirements.txt      # Python dependencies
└── README.md             # This file
```

## 🛠️ Installation

### Prerequisites

- Python 3.9+
- Redis (optional, for caching)
- Docker & Docker Compose (for containerized deployment)

### Local Development

1. **Clone the repository**
   ```bash
   git clone https://github.com/devozdemirhasancan/kick-info-api.git
   cd kick-info-api
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Playwright browsers**
   ```bash
   playwright install
   ```

5. **Configure environment** (optional)
   ```bash
   cp env.example .env
   # Edit .env with your settings
   ```

6. **Run the application**
   ```bash
   python main.py
   ```

The API will be available at `http://localhost:3030`

### Docker Deployment

1. **Build and run with Docker Compose** (includes Redis)
   ```bash
   docker-compose up -d
   ```

2. **Or build manually**
   ```bash
   docker build -t kick-api .
   docker run --env-file .env -p 3030:3030 kick-api
   ```

   **Note**: When running manually, create a `.env` file from `env.example` for configuration.

## 🔧 Configuration

Configure the application using environment variables. Copy the example file and edit as needed:

```bash
cp env.example .env
```

Available environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server host |
| `PORT` | `3030` | Server port |
| `REDIS_HOST` | `localhost` | Redis host |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_DB` | `0` | Redis database number |
| `REDIS_PASSWORD` | `null` | Redis password |
| `CACHE_TTL_SECONDS` | `300` | Cache TTL in seconds |
| `BROWSER_HEADLESS` | `true` | Run browser in headless mode |
| `BROWSER_CHANNEL` | `chrome` | Browser channel |
| `REQUEST_TIMEOUT` | `45000` | Request timeout in ms |
| `MAX_RETRIES` | `2` | Maximum retry attempts |

## 📚 API Endpoints

### Get Root Information
```http
GET /
```
Returns API information and available endpoints.

**Response:**
```json
{
  "message": "Kick.com Data API",
  "version": "2.0.0",
  "docs": "/docs",
  "redoc": "/redoc",
  "endpoints": [
    "/api/followers/user/{username}",
    "/api/viewers/user/{username}",
    "/api/cache/stats",
    "/api/cache/{username}",
    "/api/cache"
  ]
}
```

### Get Follower Count
```http
GET /api/followers/user/{username}
```
Get follower count for a Kick channel (with Redis caching).

**Parameters:**
- `username`: Channel username (e.g., 'xqc', 'pokimane')

**Response:**
```json
{
  "channel": "username",
  "viewers": 1234,
  "followers": 56789,
  "error": null
}
```

### Get Viewer Count
```http
GET /api/viewers/user/{username}
```
Get current viewer count for a Kick channel (with Redis caching).

**Parameters:**
- `username`: Channel username (e.g., 'xqc', 'pokimane')

**Response:**
```json
{
  "channel": "username",
  "viewers": 1234,
  "followers": 56789,
  "error": null
}
```

### Invalidate Channel Cache
```http
DELETE /api/cache/{username}
```
Invalidate cached data for a specific channel.

**Parameters:**
- `username`: Channel username to invalidate

**Response:**
```json
{
  "message": "Cache invalidated for channel: username"
}
```

### Clear All Cache
```http
DELETE /api/cache
```
Clear all cached data from Redis.

**Response:**
```json
{
  "message": "All cache cleared"
}
```

### Cache Statistics
```http
GET /api/cache/stats
```
Get Redis cache statistics.

### Clear Channel Cache
```http
DELETE /api/cache/{username}
```
Invalidate cache for a specific channel.

### Clear All Cache
```http
DELETE /api/cache
```
Clear all cached data.

## 🧪 Testing

Test the API with curl:

```bash
# Get follower count
curl http://localhost:3030/api/followers/user/xqc

# Get viewer count
curl http://localhost:3030/api/viewers/user/xqc

# Check cache stats
curl http://localhost:3030/api/cache/stats
```

## 🔍 Monitoring

### Health Checks

- **API Health**: `GET /` - Returns API status and endpoints
- **Cache Health**: `GET /api/cache/stats` - Returns cache connection status and statistics

### Logs

The application provides detailed logging for:
- Cache hits/misses
- Scraping operations
- Error conditions
- Performance metrics

## 🏗️ Architecture

### Modular Design

The application follows a modular architecture:

- **`api/`**: FastAPI application with endpoints and routing
- **`scraper/`**: Playwright-based web scraping with anti-detection
- **`cache/`**: Redis caching layer for performance optimization
- **`core/`**: Shared models and utilities
- **`config/`**: Configuration management

### Caching Strategy

- Data is cached for 5 minutes by default
- Cache keys follow pattern: `kick:{type}:{channel}`
- Automatic cache invalidation on errors
- Cache statistics available via API

### Anti-Detection Measures

- WebDriver property hiding
- Custom user agent
- WebGPU stubbing
- Console error suppression
- Kasada SDK mocking

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This project is for educational purposes only. Please respect Kick.com's terms of service and robots.txt. Use responsibly and avoid excessive requests that could impact their service.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [Playwright](https://playwright.dev/) - Browser automation
- [Redis](https://redis.io/) - In-memory data store
- Kick.com community for the inspiration
