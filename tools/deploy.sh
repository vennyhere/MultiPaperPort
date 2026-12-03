#!/bin/bash
# Copies the freshly built jars into dist/ and the test environment (servers must be stopped).
set -e
cd /d/Serversd/Source
cp multipaper-server/build/libs/multipaper-paperclip-1.21.11-R0.1-SNAPSHOT-mojmap.jar dist/MultiPaper-1.21.11.jar
cp MultiPaper-Master/build/libs/multipaper-master-2.12.3-all.jar dist/MultiPaper-Master-1.21.11.jar
cp dist/MultiPaper-1.21.11.jar /d/Serversd/Servers/Server1/
cp dist/MultiPaper-1.21.11.jar /d/Serversd/Servers/Server2/
cp dist/MultiPaper-Master-1.21.11.jar /d/Serversd/Servers/Master/
sha256sum dist/*.jar /d/Serversd/Servers/*/MultiPaper*.jar
