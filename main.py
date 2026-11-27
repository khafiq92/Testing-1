import json
import ssl
import threading
import urllib.request
from datetime import date

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.utils import get_color_from_hex

# Batu Pahat, Johor
LATITUDE = 1.85
LONGITUDE = 102.93

API_URL = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LATITUDE}&longitude={LONGITUDE}"
    "&current=temperature_2m,relative_humidity_2m,"
    "apparent_temperature,precipitation,weather_code,"
    "wind_speed_10m"
    "&daily=weather_code,temperature_2m_max,"
    "temperature_2m_min,precipitation_probability_max"
    "&timezone=Asia%2FKuala_Lumpur&forecast_days=7"
)

# WMO weather interpretation codes used by Open-Meteo
WEATHER_CODES = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Cloudy",
    45: "Fog",
    48: "Rime Fog",
    51: "Light Drizzle",
    53: "Drizzle",
    55: "Heavy Drizzle",
    56: "Freezing Drizzle",
    57: "Heavy Freezing Drizzle",
    61: "Light Rain",
    63: "Rain",
    65: "Heavy Rain",
    66: "Freezing Rain",
    67: "Heavy Freezing Rain",
    71: "Light Snow",
    73: "Snow",
    75: "Heavy Snow",
    77: "Snow Grains",
    80: "Light Rain Showers",
    81: "Rain Showers",
    82: "Heavy Rain Showers",
    85: "Snow Showers",
    86: "Heavy Snow Showers",
    95: "Thunderstorm",
    96: "Thunderstorm & Hail",
    99: "Heavy Thunderstorm & Hail",
}


def make_ssl_context():
    """HTTPS context that works on Android.

    Python packaged for Android does not see the phone's trusted
    certificates, so HTTPS requests fail unless we point it at the
    certificate bundle shipped with the `certifi` package.
    """
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def weather_description(code):
    return WEATHER_CODES.get(code, "Unknown")


def fmt(value, suffix=""):
    """Format an API value, showing '--' when it is missing."""
    return "--" if value is None else f"{value}{suffix}"


def format_day(iso_day):
    """Turn '2026-11-26' into 'Thu 26 Nov' (falls back to the raw text)."""
    try:
        return date.fromisoformat(iso_day).strftime("%a %d %b")
    except (TypeError, ValueError):
        return str(iso_day)


class WeatherApp(App):

    def build(self):
        self.title = "My Local Weather"

        self.root_layout = BoxLayout(
            orientation="vertical",
            padding=18,
            spacing=12
        )

        with self.root_layout.canvas.before:
            Color(*get_color_from_hex("#10243D"))
            self.bg = Rectangle(
                pos=self.root_layout.pos,
                size=self.root_layout.size
            )

        self.root_layout.bind(
            pos=self.update_bg,
            size=self.update_bg
        )

        self.add_label("MY LOCAL WEATHER", 22, "#FFFFFF")
        self.add_label("Batu Pahat, Johor", 17, "#B8D9F5")

        self.temperature = self.add_label("-- °C", 55, "#FFFFFF")
        self.condition = self.add_label(
            "Loading weather...", 19, "#FFD166"
        )
        self.details = self.add_label(
            "Humidity: -- | Wind: --", 15, "#FFFFFF"
        )
        self.feels = self.add_label(
            "Feels like: -- °C", 15, "#FFFFFF"
        )

        self.refresh_button = Button(
            text="REFRESH WEATHER",
            size_hint_y=None,
            height=48,
            background_normal="",
            background_color=get_color_from_hex("#247BA0")
        )
        self.refresh_button.bind(on_press=self.load_weather)
        self.root_layout.add_widget(self.refresh_button)

        self.add_label("7-DAY FORECAST", 19, "#FFD166")

        self.forecast_box = GridLayout(
            cols=1,
            spacing=8,
            size_hint_y=None
        )
        self.forecast_box.bind(
            minimum_height=self.forecast_box.setter("height")
        )

        scroll = ScrollView()
        scroll.add_widget(self.forecast_box)
        self.root_layout.add_widget(scroll)

        self.load_weather()
        return self.root_layout

    def update_bg(self, instance, value):
        self.bg.pos = instance.pos
        self.bg.size = instance.size

    def add_label(self, text, size, color):
        # Height scales with font size so large text (e.g. the 55px
        # temperature) is not clipped.
        label = Label(
            text=text,
            font_size=size,
            color=get_color_from_hex(color),
            size_hint_y=None,
            height=max(42, int(size * 1.4))
        )
        self.root_layout.add_widget(label)
        return label

    def load_weather(self, *args):
        # Ignore taps while a request is already running.
        if self.refresh_button.disabled:
            return
        self.refresh_button.disabled = True
        self.condition.font_size = 19
        self.condition.text = "Updating weather..."
        threading.Thread(
            target=self.fetch_weather,
            daemon=True
        ).start()

    def fetch_weather(self):
        try:
            request = urllib.request.Request(
                API_URL,
                headers={"User-Agent": "MyLocalWeather/1.0"}
            )
            with urllib.request.urlopen(
                request, timeout=15, context=make_ssl_context()
            ) as response:
                data = json.loads(response.read().decode())
        except Exception as error:
            # Show the reason so problems on the phone can be diagnosed.
            reason = f"{type(error).__name__}: {error}"[:80]
            Clock.schedule_once(
                lambda dt: self.show_error(
                    f"Connection error. Please retry.\n{reason}"
                )
            )
            return

        Clock.schedule_once(lambda dt: self.update_weather(data))

    def show_error(self, message):
        self.condition.text = message
        self.condition.font_size = 13 if "\n" in message else 19
        self.refresh_button.disabled = False

    def update_weather(self, data):
        try:
            self.render_weather(data)
        except (KeyError, IndexError, TypeError):
            self.show_error("Unexpected data. Please retry.")
            return
        self.refresh_button.disabled = False

    def render_weather(self, data):
        current = data["current"]

        self.temperature.text = fmt(current.get("temperature_2m"), " °C")
        self.condition.text = weather_description(
            current.get("weather_code")
        )
        self.details.text = (
            f"Humidity: {fmt(current.get('relative_humidity_2m'), '%')}"
            "   |   "
            f"Wind: {fmt(current.get('wind_speed_10m'), ' km/h')}"
        )
        self.feels.text = (
            f"Feels like: {fmt(current.get('apparent_temperature'), ' °C')}"
            "   |   "
            f"Rain: {fmt(current.get('precipitation'), ' mm')}"
        )

        self.forecast_box.clear_widgets()

        daily = data["daily"]
        for i, day in enumerate(daily["time"]):
            description = weather_description(daily["weather_code"][i])
            minimum = fmt(daily["temperature_2m_min"][i], "°C")
            maximum = fmt(daily["temperature_2m_max"][i], "°C")
            rain_chance = fmt(
                daily["precipitation_probability_max"][i], "%"
            )

            row = Label(
                text=(
                    f"{format_day(day)}  |  {description}\n"
                    f"{minimum} - {maximum}  |  Rain: {rain_chance}"
                ),
                font_size=15,
                color=(1, 1, 1, 1),
                size_hint_y=None,
                height=65,
                halign="left",
                valign="middle"
            )
            row.bind(
                size=lambda obj, val: setattr(obj, "text_size", val)
            )
            self.forecast_box.add_widget(row)


if __name__ == "__main__":
    WeatherApp().run()
