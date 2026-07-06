# Use a lightweight, official Python image
FROM python:3.11-slim

# Install uv inside the container
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set working directory inside the container
WORKDIR /app

# Copy dependency files first to leverage Docker layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies into the system environment (efficient for containers)
RUN uv pip install --system -r pyproject.toml

# Copy the rest of the application files
COPY . .

# Expose the port your application runs on (e.g., 8501 for Streamlit, 8000 for FastAPI)
# Change this depending on what app2.py uses!
EXPOSE 8501

# Command to run your app (Assuming app2.py is your main entrypoint)
# Adjust the command if it's not a Streamlit app (e.g., ["python", "app2.py"])
CMD ["streamlit", "run", "app2.py", "--server.port=8501", "--server.address=0.0.0.0"]