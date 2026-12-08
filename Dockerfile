FROM python:3.13-slim
WORKDIR /app
COPY app.py .
USER 10001:10001
EXPOSE 5555
CMD ["python", "-u", "app.py"]
