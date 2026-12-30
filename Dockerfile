# A plain image with no dependencies to install, because the project uses only
# the Python standard library. This file has not been built or run; see the
# "What is verified" table in README.md.
FROM python:3.12-slim

WORKDIR /app
COPY . /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

ENTRYPOINT ["python", "-m", "docuagent"]
CMD ["eval"]
