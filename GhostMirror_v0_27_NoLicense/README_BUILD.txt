GHOSTMIRROR v0.27 - BUILD THE EXE  (Windows 10/11)
==================================================
1. Install Python 3.10+ from python.org (tick "Add python.exe to PATH") - only needed to BUILD.
2. Download scrcpy for Windows (github.com/Genymobile/scrcpy/releases), unzip it, and copy the whole
   folder into THIS folder, renamed to:   scrcpy
   (it must contain scrcpy.exe and adb.exe)
3. Double-click  build_exe.bat   (needs internet, takes a few minutes).
4. Result:  dist\GhostMirror.exe   and   dist\scrcpy\
   Copy both to any folder you like and run GhostMirror.exe. Python is NOT needed to run it.

Notes
- Settings (ghostmirror_settings.json), logs (scrcpy_log.txt) and saved volumes are stored next to the exe.
- All features are the same as running ghostmirror.py: hidden taskbar icon, capture protection,
  smooth corners, drag/stretch handles, Wi-Fi, sound controls.
- The first start of a one-file exe takes a few seconds (it unpacks itself).
- Some antivirus programs warn about new PyInstaller exes. If so, add GhostMirror.exe to the exclusions.
- If scrcpy/adb are in your PATH instead, the exe finds them there.

TELUGU:
1) Python install చేయండి (build కోసం మాత్రమే).  2) scrcpy zip ను unzip చేసి, ఈ folder లో "scrcpy" పేరుతో పెట్టండి.
3) build_exe.bat double-click చేయండి.  4) dist\GhostMirror.exe + dist\scrcpy folder - ఇవి ఎక్కడికైనా కాపీ చేసి వాడండి.


v0.27 NO-LICENSE VERSION: no key, no activation, no license window. It starts and mirrors right away.
