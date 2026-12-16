FROM mcr.microsoft.com/playwright/python:v1.56.0-noble
RUN pip install --no-cache-dir playwright==1.56.0
COPY browser_flow.py /checks/browser_flow.py
CMD ["python", "-u", "/checks/browser_flow.py"]
