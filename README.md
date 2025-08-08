# 🤖 Smart RAG API - Document Q&A System

A comprehensive Retrieval-Augmented Generation (RAG) API that can answer questions based on information extracted from any document type — including PDFs, Word files, images (OCR), .txt, and even small databases.

## 🚀 Features

- **Multi-format Document Support**: PDF, DOCX, TXT, Images (JPG, PNG, etc.), CSV, SQLite DB
- **OCR Capabilities**: Extract text from images and scanned documents
- **Vector Search**: Fast similarity search using ChromaDB
- **LLM Integration**: Powered by Google's Gemini model
- **Multimodal Support**: Handle both text and image-based questions
- **Web Interface**: Beautiful Streamlit frontend
- **Docker Support**: Easy deployment with containerization
- **RESTful API**: Clean FastAPI endpoints

## 📋 Prerequisites

- Python 3.11+
- Google Generative AI API Key
- Docker (optional, for containerized deployment)

## 🛠️ Installation

### Option 1: Local Installation

1. **Clone the repository**
   ```bash
   git clone git@github.com:SoRaS20/universal-rag-bot.git
   cd universal-rag-bot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp env_example.txt .env
   # Edit .env and add your Google API key
   # Make sure the key is a placeholder in env_example.txt; do NOT commit real keys
   ```

4. (Windows optional) Use the installation helper if PyMuPDF gives issues
   ```bash
   python install.py
   ```

4. **Install Tesseract OCR** (for image processing)
   - **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
   - **macOS**: `brew install tesseract`
   - **Ubuntu**: `sudo apt-get install tesseract-ocr`

### Option 2: Docker Deployment

1. **Set up environment variables**
   ```bash
   cp env_example.txt .env
   # Edit .env and add your Google API key
   ```

2. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

## 🚀 Usage

### Starting the API Server

```bash
# Local installation
python start.py  # interactive: choose API, Streamlit, or both

# Or directly run API
python main.py

# Or with uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Starting the Web Interface

```bash
# Local installation
streamlit run streamlit_app.py

# Docker (automatically started with docker-compose)
# Access at http://localhost:8501
```

## 📚 API Documentation

### Endpoints

#### 1. Upload Document
```http
POST /upload
Content-Type: multipart/form-data

file: [document file]
```

**Response:**
```json
{
  "file_id": "uuid",
  "filename": "document.pdf",
  "file_type": "application/pdf",
  "chunks_processed": 15,
  "message": "Document processed successfully"
}
```

#### 2. Query Documents

Current API expects form data (compatible with the Streamlit app):

```http
POST /query
Content-Type: application/x-www-form-urlencoded (or multipart/form-data)

question=What does the invoice say about payment terms?&file_id=<optional>&image_base64=<optional>
```

Curl example (form):

```bash
curl -X POST "http://localhost:8000/query" \
  -F "question=What does the invoice say about payment terms?" \
  -F "file_id=<optional_specific_file_id>" \
  -F "image_base64=<optional_base64_image>"
```

Alternative JSON contract (if you enable the JSON-based route in `main.py`):

```http
POST /query
Content-Type: application/json

{
  "question": "What does the invoice say about payment terms?",
  "image_base64": "optional_base64_encoded_image",
  "file_id": "optional_specific_file_id"
}
```

**Response:**
```json
{
  "answer": "The invoice states that payment is due within 30 days...",
  "context": "Payment terms: Net 30 days...",
  "sources": [
    {
      "filename": "invoice.pdf",
      "chunk_index": 2,
      "page": 1,
      "similarity_score": 0.85
    }
  ],
  "confidence": 0.85
}
```

#### 3. List Files
```http
GET /files
```

#### 4. Delete File
```http
DELETE /files/{file_id}
```

## 🎯 Example Workflows

### 1. Upload and Query a PDF
```bash
# Upload a PDF
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf"

# Query the document
curl -X POST "http://localhost:8000/query" \
  -F "question=What are the main points in the document?"
```

### 2. Analyze an Image
```bash
# Upload an image
curl -X POST "http://localhost:8000/upload" \
  -F "file=@image.jpg"

# Query with image analysis
curl -X POST "http://localhost:8000/query" \
  -F "question=What text is visible in this image?" \
  -F "image_base64=$(base64 -w0 image.jpg)"
```

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   Document      │    │   Vector        │
│   Application   │───▶│   Processor     │───▶│   Store         │
│                 │    │                 │    │   (ChromaDB)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   LLM Service   │    │   OCR Engine    │    │   Embedding     │
│   (Gemini)      │    │   (Tesseract)   │    │   Model         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🔧 Configuration

### Environment Variables

- `GOOGLE_API_KEY`: Your Google Generative AI API key
- `CHUNK_SIZE`: Size of text chunks (default: 1000)
- `CHUNK_OVERLAP`: Overlap between chunks (default: 200)
- `TOP_K_RESULTS`: Number of search results (default: 5)

Notes:
- Keep `.env` local and private. Do not commit real keys. `env_example.txt` should only contain placeholders.
- Vector store persists under `./chroma_db` (ignored by git).

### Supported File Types

| Format | Extensions | Processing Method |
|--------|------------|-------------------|
| PDF | `.pdf` | PyMuPDF + OCR for images |
| Word | `.docx` | python-docx |
| Text | `.txt` | Direct text processing |
| Images | `.jpg`, `.png`, `.bmp`, `.tiff` | OCR (Tesseract + EasyOCR) |
| CSV | `.csv` | pandas |
| SQLite | `.db` | sqlite3 |

## 🐳 Docker Deployment

### Quick Start
```bash
# Build and run with Docker Compose
docker-compose up --build

# Access the API at http://localhost:8000
# Access the web interface at http://localhost:8501
```

The API container includes Tesseract OCR preinstalled. For local (non-Docker) runs, install Tesseract separately as described above.

### Individual Services
```bash
# Build API only
docker build -t rag-api .

# Run API
docker run -p 8000:8000 -e GOOGLE_API_KEY=your_key rag-api
```

## 🧪 Testing

### API Health Check
```bash
curl http://localhost:8000/
```

### Sample Test Files
Create test files in the `test_files/` directory:
- `sample.pdf` - Test PDF document
- `sample.docx` - Test Word document
- `sample.jpg` - Test image for OCR
- `sample.csv` - Test CSV data

## 📊 Monitoring

### Vector Store Statistics
```bash
curl http://localhost:8000/files
```

### Health Metrics
- Total documents processed
- Chunks created
- Search performance
- API response times

## 🔒 Security Considerations

- Store API keys securely using environment variables
- Implement rate limiting for production use
- Add authentication for multi-user environments
- Validate file uploads and sanitize inputs

## 🚀 Production Deployment

### Environment Setup
1. Set up a production database for ChromaDB
2. Configure reverse proxy (nginx)
3. Set up SSL certificates
4. Implement logging and monitoring
5. Add authentication and authorization

### Scaling Considerations
- Use Redis for caching
- Implement load balancing
- Consider using cloud vector databases
- Optimize embedding models for your use case

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

1. **OCR not working**
   - Ensure Tesseract is installed
   - Check system dependencies

2. **API key errors**
   - Verify GOOGLE_API_KEY is set correctly
   - Check API key permissions

3. **Memory issues**
   - Reduce chunk size
   - Use smaller embedding models

4. **Docker build failures**
   - Check Docker version
   - Clear Docker cache: `docker system prune`

5. **Query route mismatch (tests vs API)**
   - The active `/query` route expects form data. If using `test_api.py` (which sends JSON), either update the test to send form data or enable the JSON route in `main.py` (see commented section).

### Getting Help

- Check the API documentation at `http://localhost:8000/docs`
- Review logs for error messages
- Test individual components separately

## 🎉 Acknowledgments

- Google Generative AI for the Gemini model
- ChromaDB for vector storage
- Streamlit for the web interface
- The open-source community for various libraries 