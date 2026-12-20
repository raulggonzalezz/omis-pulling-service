FROM nexus-docker-proxy.bigdata.de.airbusds.corp/python:3.10-slim
 
WORKDIR /app 

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --index-url 'https://u70891:D33ae012fD$.@nexus.bigdata.de.airbusds.corp/repository/ed-isdf-pypi/simple'  trace-core

COPY . /app 

RUN chmod -R a+rX /app && mkdir -p /app/logs && chown -R 999:999 /app

USER 999  

ENV PYTHONPATH=/app    

CMD [
    "python",
    "src/app/main.py",
    "--environment", "getafe",
    "--config-source", "bitbucket",
    "--config-app-path", "omis-pulling-service"
]