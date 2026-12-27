# 1. Start from a small official Python image.
FROM python:3.12-slim

# 2. Don't write .pyc files; send logs straight to the console.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Work inside /app in the container.
WORKDIR /app

# 4. Copy the project in and install it (no dev tools in production).
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# 5. Run as a regular user, not root.
RUN useradd --create-home appuser
USER appuser

# 6. Document the port and start the server.
ENV PORT=8000
EXPOSE 8000
CMD ["ssg-readiness"]