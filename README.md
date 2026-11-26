# Testing-1
Tony Stark

## My Local Weather (Kivy)

A small Kivy app showing current weather and a 7-day forecast for
Batu Pahat, Johor, using the free [Open-Meteo](https://open-meteo.com/) API
(no API key needed).

```bash
pip install -r requirements.txt
python main.py
```

To build for Android with Buildozer, run `buildozer init` and set
`requirements = python3,kivy` and `android.permissions = INTERNET`
in `buildozer.spec`.
