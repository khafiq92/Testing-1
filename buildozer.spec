[app]
title = My Local Weather
package.name = mylocalweather
package.domain = org.khafiq
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = .github,bin,.buildozer,__pycache__
version = 1.1
requirements = python3,kivy==2.3.0,openssl,certifi
orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 34
android.minapi = 24
android.archs = arm64-v8a
p4a.branch = v2024.01.21
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
