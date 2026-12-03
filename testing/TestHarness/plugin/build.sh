#!/bin/bash
# Builds MPTest.jar against the MultiPaper API and installs it on both test servers (which must be stopped)
cd "$(dirname "$0")"
J="/c/Program Files/Eclipse Adoptium/jdk-21.0.10.7-hotspot/bin"
CP="../../../Source/multipaper-api/build/libs/multipaper-api-1.21.11-R0.1-SNAPSHOT.jar;$(find ../../Server1/libraries -name '*.jar' | tr '\n' ';')"
rm -rf out; mkdir out
"$J/javac" -nowarn -d out -cp "$CP" src/mpt/MPTest.java 2>&1 | grep -v "^Note" 
[ -f out/mpt/MPTest.class ] || exit 1
"$J/jar" cf MPTest.jar plugin.yml -C out . && cp MPTest.jar ../../Server1/plugins/ && cp MPTest.jar ../../Server2/plugins/ && echo built
