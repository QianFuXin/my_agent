FROM python:3.12-slim-bookworm
# Setup a non-root user for security
RUN groupadd --system --gid 999 nonroot \
 && useradd --system --gid 999 --uid 999 --create-home nonroot
WORKDIR /app
# Install dependencies first (cache-friendly intermediate layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Copy the project source code
COPY --chown=nonroot:nonroot . /app
# Use the non-root user to run the application
USER nonroot
EXPOSE 80002
CMD ["python", "main.py"]