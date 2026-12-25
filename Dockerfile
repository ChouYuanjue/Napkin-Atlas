FROM python:3.12-alpine
WORKDIR /app
COPY site ./site
COPY serve.py .
USER nobody
EXPOSE 8000
CMD ["python","serve.py","--bind","0.0.0.0","--port","8000"]
