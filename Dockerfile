FROM python:3.12-slim

# 1) Java (you already had this)
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-21-jre-headless curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# 2) Add Hadoop client libs so libhdfs.so exists (needed by pyarrow.hdfs)
ARG HADOOP_VER=3.3.6
RUN curl -fsSL https://downloads.apache.org/hadoop/common/hadoop-${HADOOP_VER}/hadoop-${HADOOP_VER}.tar.gz \
    | tar -xz -C /opt && ln -s /opt/hadoop-${HADOOP_VER} /opt/hadoop

# 3) Java & Hadoop envs so PyArrow can find libhdfs and the JVM
ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
ENV HADOOP_HOME=/opt/hadoop
# Where native libhdfs.so lives:
ENV LD_LIBRARY_PATH=/opt/hadoop/lib/native:${JAVA_HOME}/lib/server:${LD_LIBRARY_PATH}
# Hadoop opts tell JVM where native libs are:
ENV HADOOP_OPTS="-Djava.library.path=/opt/hadoop/lib/native"
# Classpath so Hadoop client jars are visible:
ENV CLASSPATH="/opt/hadoop/share/hadoop/common/*:/opt/hadoop/share/hadoop/common/lib/*:/opt/hadoop/share/hadoop/hdfs/*:/opt/hadoop/share/hadoop/hdfs/lib/*"
# Arrow hint for libhdfs:
ENV ARROW_LIBHDFS_DIR=/opt/hadoop/lib/native
# (Optional) keep your JAVA on PATH
ENV PATH="${JAVA_HOME}/bin:${PATH}"

WORKDIR /app

# 4) Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5) App code
COPY app ./app
COPY alembic.ini .
COPY alembic ./alembic

ENV PYTHONUNBUFFERED=1

# 6) Create data folders inside container so mounts work
RUN mkdir -p /app/data_pipeline/data/uploads /app/data_pipeline/data/parsed_json \
    /app/data_pipeline/data/search_cache /app/data_pipeline/matcher

# 7) 💥 Add libmagic at the end (fast, isolated layer)
RUN apt-get update && apt-get install -y --no-install-recommends libmagic1 && rm -rf /var/lib/apt/lists/*

COPY data_pipeline ./data_pipeline
ENV PYTHONPATH=/app

# NOTE: docker-compose overrides this with: ["python","-m","app.services.kafka_consumer"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
