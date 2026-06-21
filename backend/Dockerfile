FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .
COPY emission_factors /emission_factors

# Initialize an empty SQLite database file so it exists before startup
# (This ensures permissions are correct when SQLAlchemy tries to use it)
RUN touch /app/carbonmind.db

# Expose port
EXPOSE 8080

# Command to run the application (Cloud Run uses PORT environment variable, usually 8080)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
