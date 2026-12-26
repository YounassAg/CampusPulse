FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -r app && mkdir -p instance && chown app instance
USER app
EXPOSE 5000
CMD ["gunicorn", "-c", "gunicorn.conf.py", "run:app"]