# MULTiSmartDump intégré à DocServer

Copie embarquée du moteur Python de MULTiSmartDump (snapshot fourni MULTiSmartDump.zip du 12 octobre 2026). Les cinq modules du moteur sont repris à l'identique. Seul le point d'entrée du paquet a été simplifié : ni GUI Tkinter, ni cache, ni liste globale utilisateur. Le profil Reprise kOA reprend le profil livré précédemment ; il inclut maintenant DocServer et n'écrit plus dans ~/.smart_dumper.

Les profils restent modifiables dans les sous-dossiers `Profil_*` : `profil.json`, `profil.smartignore`, `reprise.py`. Ne pas installer de scripts non fiables. Les `.smartignore` des dépôts sont également lus par le moteur du profil. Les inventaires ne copient pas les bases. Les exclusions ne constituent pas une garantie de confidentialité : revoir le ZIP avant partage.

Le snapshot original ne contient pas de licence explicite. Conserver cette attribution et ne pas inférer une licence de redistribution publique. Cette copie est destinée au poste du propriétaire des sources.

Code scope is supplied by live C0 owner registers; profiles cannot introduce third-party code roots. See docs/13-SMARTDUMP-DELIVERY.md.
