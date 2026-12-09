# Bad Dockerfile - intentionally has issues
FROM python:latest
RUN pip install -r requirements.txt
ADD . /app
WORKDIR /app
EXPOSE 8000
CMD ["python", "app.py"]
