FROM python:3.14-slim

# Set working directory
WORKDIR /app

# Install system dependencies (graphviz for visualization)
RUN apt-get update && apt-get install -y graphviz && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . /app

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Expose any ports if needed (none for CLI)

# Set entrypoint
ENTRYPOINT ["python", "-m", "compiler.entrypoint"]
