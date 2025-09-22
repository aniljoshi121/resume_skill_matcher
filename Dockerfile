FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y build-essential libxml2-dev libxslt1-dev && rm -rf /var/lib/apt/lists/*

# Copy all project files to /app
COPY . /app

RUN pip install --upgrade pip
RUN pip install --no-cache-dir streamlit pandas openpyxl python-docx pdfminer.six rapidfuzz

EXPOSE 8501


# Start Streamlit referencing your app file in /app
CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
