[app]
title = My Local Weather
package.name = mylocalweather
package.domain = org.khafiq
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = .github,bin,.buildozer,__pycache__
version = 1.0
requirements = python3,kivy==2.3.1,charset-normalizer==3.3.2
orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 34
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
