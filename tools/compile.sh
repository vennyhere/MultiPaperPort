#!/bin/bash
cd /d/Serversd/Source
export JAVA_HOME="/c/Program Files/Eclipse Adoptium/jdk-21.0.10.7-hotspot"
./gradlew :multipaper-server:compileJava --no-configuration-cache > logs/server-compile.log 2>&1
echo "exit=$?"
python tools/errs.py
