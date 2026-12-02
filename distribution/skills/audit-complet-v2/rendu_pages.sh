#!/bin/bash
# Rendu réel d'un rapport Word : l'ouvre dans Pages et l'exporte en PDF, pour relire chaque page.
#   bash rendu_pages.sh <fichier.docx> <sortie.pdf>
# Pages est cloisonné : la copie de travail et l'export passent par ~/Downloads.
set -e
SRC="$1"; DST="$2"
[ -f "$SRC" ] && [ -n "$DST" ] || { echo "usage : rendu_pages.sh <fichier.docx> <sortie.pdf>"; exit 2; }
[ -d /Applications/Pages.app ] || { echo "Pages absent : rendu non vérifiable sur ce poste"; exit 3; }
T="$HOME/Downloads/.rendu-audit-$$"; BASE="rendu-audit-$$"
mkdir -p "$T"; cp "$SRC" "$T/$BASE.docx"
open -a Pages "$T/$BASE.docx"
osascript - "$BASE" "$T/$BASE.pdf" <<'OSA'
on run argv
  set base to item 1 of argv
  set dst to item 2 of argv
  with timeout of 180 seconds
    tell application "Pages"
      set d to missing value
      repeat 80 times
        set trouves to (every document whose name starts with base)
        if (count of trouves) > 0 then
          set d to item 1 of trouves
          exit repeat
        end if
        delay 0.5
      end repeat
      if d is missing value then error "document non ouvert par Pages"
      delay 2
      export d to POSIX file dst as PDF
      close d saving no
    end tell
  end timeout
end run
OSA
mv "$T/$BASE.pdf" "$DST"; rm -rf "$T"
python3 - "$DST" <<'PY'
import re, sys
b = open(sys.argv[1], 'rb').read()
print('rendu écrit :', sys.argv[1], '·', len(re.findall(rb'/Type\s*/Page[^s]', b)), 'pages')
PY
