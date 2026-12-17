FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir numpy pymupdf==1.28.0 certifi
COPY . .
RUN useradd -r -u 10001 khoj && chown -R khoj data
USER khoj
EXPOSE 8790
CMD ["python", "server.py", "8790"]
