[app]
title = J.A.R.V.I.S. AI
package.name = jarvisai
package.domain = org.rasikh.jarvis
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,txt,ico,json
version = 1.0
icon.filename = %(source.dir)s/icon.png
requirements = python3,kivy==2.3.0,plyer,pyjnius,android,certifi,edge-tts,aiohttp,aiosignal,attrs,frozenlist,multidict,propcache,yarl,typing-extensions
orientation = portrait

android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1

android.accept_sdk_license = True
android.permissions = INTERNET,RECORD_AUDIO,CAMERA,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,CALL_PHONE,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,MODIFY_AUDIO_SETTINGS

android.build_tools_version = 33.0.2
