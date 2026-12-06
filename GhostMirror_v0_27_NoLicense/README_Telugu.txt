GHOSTMIRROR v0.9 - Capture Protection (WDA_EXCLUDEFROMCAPTURE)
================================================================

కొత్తగా: "Capture protection" checkbox (default ON).
ON ఉన్నప్పుడు Phone Preview window మరియు GhostMirror control window
Screen Share / Screen Recording / Screenshot లో కనిపించవు
(Windows API: SetWindowDisplayAffinity + WDA_EXCLUDEFROMCAPTURE).

ఎలా పనిచేస్తుంది:
- Windows ఈ API ని ఆ process సొంత window మీదే అనుమతిస్తుంది.
  scrcpy వేరే process కాబట్టి, GhostMirror ఒక host window తయారుచేసి
  scrcpy window ని దానిలో embed చేస్తుంది, ఆ host కి protection వేస్తుంది.
- Host window కి taskbar button ఉండదు.

అవసరాలు:
- Windows 10 version 2004 (build 19041) లేదా కొత్తది.
  పాత Windows లో black box గా కనిపిస్తుంది (WDA_MONITOR fallback).
- Checkbox మార్చితే కొత్త START MIRROR నుంచి వర్తిస్తుంది
  (Preview నడుస్తుంటే వెంటనే ON/OFF అవుతుంది).
- OFF చేస్తే v0.5 లాగా normal scrcpy window + taskbar-hide పనిచేస్తుంది.

వాడే విధానం: install_dependencies.bat -> run_ghostmirror_background.bat
-> START MIRROR. పూర్తిగా ఆపడానికి tray icon > Exit GhostMirror.

v0.7 మార్పులు:
- Full screen preview (default ON): Preview మొత్తం screen ను కప్పుతుంది.
  Ctrl+Alt+F = full screen / చిన్న window మార్చడం
  Ctrl+Alt+Q = preview ఆపడం (tray icon > Stop mirroring కూడా పనిచేస్తుంది)
- scrcpy Taskbar button తొలగింపు సరిచేయబడింది (embed ముందు window hide/show).
- Display scaling (125%/150%) వల్ల వచ్చిన నల్ల పట్టీ సరిచేయబడింది.
- Phone portrait కాబట్టి full screen లో రెండు వైపులా నల్ల పట్టీలు ఉంటాయి.

v0.8 మార్పులు:
- Default: సాధారణ phone-size Overlay window (always on top, taskbar icon లేదు).
- పైన సన్నని strip ను drag చేసి window ను కదిలించవచ్చు.
- Full screen ఇప్పుడు optional (checkbox / Ctrl+Alt+F).

v0.9 మార్పులు:
- scrcpy Taskbar button ను Windows ITaskbarList::DeleteTab తో ప్రతి 0.5 సెకన్లకు
  తొలగిస్తుంది (scrcpy process లోని అన్ని windows కు).

v0.10: Audio పూర్తిగా తొలగించబడింది (scrcpy --no-audio). Video మాత్రమే.

v0.11: Smooth & low-latency mode: 60 fps, H.264, display-buffer 0, low-latency encoder hint.
USB 3 cable/port వాడండి; scrcpy ను latest version కి update చేయండి.

v0.12:
- Landscape mode: window వెడల్పుగా మారుతుంది (Ctrl+Alt+L). Phone లో app rotate చేస్తే video కూడా follow అవుతుంది (scrcpy: Alt+R తో screen rotate).
- Opacity slider 0-100% (Ctrl+Alt+Up/Down ±10).
- "Lowest latency (fastest)" quality (default): 960px, 6M, 60fps, buffer 0.

v0.14: మీ scrcpy version సపోర్ట్ చేసే options మాత్రమే వాడుతుంది. scrcpy వెంటనే ఆగిపోతే కారణం popup లో చూపిస్తుంది
(scrcpy_log.txt ఫైల్ లో కూడా ఉంటుంది). Preview రాకపోతే: adb devices లో phone "device" అని ఉండాలి.

v0.15: Border/black bars లేవు - phone screen మాత్రమే (window phone aspect కి సరిగ్గా సరిపోతుంది).
- Window కదిలించడానికి: Ctrl+Alt నొక్కి mouse left button తో drag చేయండి.
- Landscape checkbox ఇప్పుడు phone ను నిజంగా rotate చేస్తుంది; window ఆటోమేటిక్ గా ఆకారం మార్చుకుంటుంది.
- Opacity: Ctrl+Alt+Up/Down. Full screen కూడా aspect ratio కి సరిపోతుంది.

v0.16: Phone screen size scrcpy log నుండి ఖచ్చితంగా తీసుకుని window ను అదే ఆకారంలో చేస్తుంది (పక్క బూడిద/నల్ల పట్టీలు ఉండవు).
పైన చిన్న తెల్ల dragger (pill) ను పట్టుకుని window ను ఎక్కడికైనా తరలించవచ్చు. Ctrl+Alt+drag కూడా పనిచేస్తుంది.

v0.17: గుండ్రని మూలలు (Rounded corners) - slider 0-60 px, default 28. Phone screen సహా మొత్తం window గుండ్రంగా కత్తిరించబడుతుంది.

v0.18:
- Phone screen ఖచ్చితమైన సైజ్ లో scrcpy window తయారవుతుంది; మేము stretch చేయము -> పక్క నల్ల/బూడిద భాగాలు ఉండవు.
- Windows 11 smooth (anti-aliased) గుండ్రని మూలలు (default ON). "Extra-large corners" slider ఐచ్ఛికం (అంచు కొద్దిగా గరుకుగా).
- Full screen తొలగించబడింది. Phone screen height box తో సైజ్ మార్చండి (Mirror ను మళ్లీ START చేయాలి).

v0.19:
- చాలా smooth గుండ్రని మూలలు: 40px స్థిరం (slider లేదు). సన్నని నలుపు అంచు (rim) anti-aliased గా గీయబడుతుంది -> stair-step లేదు.
- Window size స్థిరం: 6.83-inch phone screen నిజమైన సైజ్ (మీ monitor DPI ప్రకారం), width/height boxes తొలగించబడ్డాయి.
- Sound: "SOUND DISCONNECTED" బటన్ (default) - scrcpy కి --no-audio ఇస్తుంది, audio connection అసలు తెరవదు.
  బటన్ నొక్కితే sound connect అవుతుంది (preview auto-restart). మళ్లీ నొక్కితే పూర్తిగా disconnect.
- "MUTE PHONE SPEAKER": phone లోని media/ring/notification/system volume 0 చేస్తుంది (alarm తాకదు).
  మళ్లీ నొక్కితే పాత volume restore అవుతుంది (phone_volumes.json లో save అవుతుంది; Exit చేసినా restore అవుతుంది).

v0.20:
- Screen ను సాగదీయడానికి (stretch): overlay కింద ఉన్న చిన్న తెల్ల pill ను పైకి/కిందికి drag చేయండి.
  Phone ఆకారం మారదు (width ఆటోమేటిక్), నల్ల పట్టీలు రావు. పైన ఉన్న pill తో window ను కదిలించండి.
- మీరు ఎంచుకున్న సైజ్ గుర్తుంటుంది (ghostmirror_settings.json). Reset: బటన్ లేదా Ctrl+Alt+R.

v0.21: USB + Wi-Fi.
- Connection: Auto (USB first) / USB only / Wi-Fi only.
- SET UP WI-FI: phone ను USB తో కనెక్ట్ చేసి నొక్కండి -> IP కనుగొని Wi-Fi connect చేస్తుంది -> తర్వాత cable తీసేయవచ్చు.
- CONNECT / DISCONNECT బటన్లు, PAIR (Android 11+ Wireless debugging).
- Wi-Fi లో stream తేలికగా (800px, 4M) + phone Wi-Fi low-latency mode ప్రయత్నిస్తుంది. 5 GHz Wi-Fi, router దగ్గర వాడండి.
- Window లో scroll bar వచ్చింది.

==== v0.24 kotha features ====
1. Quality profiles: Lowest latency / Gaming / Balanced / Reading / Battery saver / Original. USB, Wi-Fi ki separate settings.
2. Panic hide: Ctrl+Alt+H nokkithe overlay + window instantly dhaaguthayi (mirroring aagadu). Malli nokkithe vasthayi. Tray menu lo kuda undi.
3. License expiry warning: 1 roju, 1 gantha, 10 nimishalu mundu tray notification. Ee roju kante takkuva unte status yellow.
4. Settings gurthupettukuntundi: profile, connection, opacity, on-top, capture protection, landscape, sound, overlay position.
5. DIAGNOSTICS button: report copy / save (diagnostics.txt). Problem unte aa report pampandi.

==== v0.25 ====
Short key: 10 characters (udaharana: K7M2P-9XQ4T). License window lo type chesina/paste chesina chalu.
5 saarlu thappu key kotte konni nimishalu lock avutundi.

==== v0.26 : kotha black & white UI ====
Chinna window (440x660). Tabs: Connect / Display / Sound / Account. START / STOP eppudu kindha kanipistayi.
Shortcuts list Account tab lo undi.
