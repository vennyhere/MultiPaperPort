#!/bin/bash
# Squash edits in the generated repos into their file-patch commits, rebuild the patch files, build the server jar
# and deploy it to dist/ and the test servers. Servers must be stopped before deploying.
set -e
cd /d/Serversd/Source
export JAVA_HOME="/c/Program Files/Eclipse Adoptium/jdk-21.0.10.7-hotspot"
for r in multipaper-server/src/minecraft/java paper-server; do
  if [ -n "$(git -C $r status --porcelain)" ]; then
    git -C $r add -A
    git -C $r commit -qm wip
    git -C $r reset -q --soft HEAD~1
    git -C $r commit -q --amend --no-edit
  fi
done
./gradlew rebuildAllServerFilePatches --no-configuration-cache > logs/rebuild.log 2>&1 || { tail -20 logs/rebuild.log; exit 1; }
./gradlew :multipaper-master:shadowJar --no-configuration-cache > logs/master.log 2>&1 || { tail -20 logs/master.log; exit 1; }
./gradlew createMojmapPaperclipJar --no-configuration-cache > logs/paperclip.log 2>&1 || { grep -n "error:" logs/paperclip.log | head -20; exit 1; }
./gradlew --stop > /dev/null 2>&1 || true
bash tools/deploy.sh
