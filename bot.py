# -*- coding: utf-8 -*-

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

import requests
import math
import mgrs

from datetime import datetime
from astral.moon import phase

TOKEN = "8594807108:AAF608YAvGt5ZV985zbDJ1aljR5pXrhl4bQ"
API_KEY = "d9defe7d7e4ea4d3efd1f2bf8865466f"

m = mgrs.MGRS()


# ---------------------------
# FASE LUNAR
# ---------------------------
def fase_lunar():

    hoy = datetime.utcnow()
    f = phase(hoy)

    if f == 0:
        return "🌑 Luna nueva"
    elif 1 <= f <= 6:
        return "🌒 Luna creciente"
    elif f == 7:
        return "🌓 Cuarto creciente"
    elif 8 <= f <= 13:
        return "🌔 Gibosa creciente"
    elif f == 14:
        return "🌕 Luna llena"
    elif 15 <= f <= 20:
        return "🌖 Gibosa menguante"
    elif f == 21:
        return "🌗 Cuarto menguante"
    else:
        return "🌘 Luna menguante"


# ---------------------------
# DIRECCION DEL VIENTO
# ---------------------------
def direccion_viento(grados):

    dirs = ["N","NE","E","SE","S","SW","W","NW"]
    ix = round(grados / 45) % 8

    return dirs[ix]


# ---------------------------
# CONVERSION UTM SIMPLE
# ---------------------------
def latlon_a_utm(lat, lon):

    zone = int((lon + 180) / 6) + 1

    x = lon * 20037508.34 / 180
    y = math.log(math.tan((90 + lat) * math.pi / 360)) / (math.pi / 180)
    y = y * 20037508.34 / 180

    return zone, round(x), round(y)


# ---------------------------
# MGRS → LAT/LON
# ---------------------------
def mgrs_a_latlon(coord):

    try:

        latlon = m.toLatLon(coord)

        return latlon[0], latlon[1]

    except:

        return None, None


# ---------------------------
# OBTENER CLIMA
# ---------------------------
def obtener_clima(lat, lon):

    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric&lang=es"

    return requests.get(url).json()


# ---------------------------
# PRONOSTICO
# ---------------------------
def obtener_pronostico(lat, lon):

    url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}&units=metric&lang=es"

    return requests.get(url).json()


# ---------------------------
# MENSAJE CLIMA
# ---------------------------
def construir_reporte(data, lat, lon):

    ciudad = data["name"]
    pais = data["sys"]["country"]

    temp = data["main"]["temp"]
    sens = data["main"]["feels_like"]

    temp_min = data["main"]["temp_min"]
    temp_max = data["main"]["temp_max"]

    hum = data["main"]["humidity"]
    pres = data["main"]["pressure"]

    viento = data["wind"]["speed"]
    dir_viento = direccion_viento(data["wind"]["deg"])

    nubes = data["clouds"]["all"]

    vis = data.get("visibility",0) / 1000

    clima_desc = data["weather"][0]["description"]

    amanecer = datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M")
    atardecer = datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M")

    luna = fase_lunar()

    zone,x,y = latlon_a_utm(lat,lon)

    respuesta = f"""
📍 {ciudad} ({pais})

🌡 Temperatura: {temp}°C
🥵 Sensacion: {sens}°C
📈 Max: {temp_max}°C
📉 Min: {temp_min}°C

💧 Humedad: {hum}%
🧭 Presion: {pres} hPa

🌬 Viento: {viento} m/s {dir_viento}
☁ Nubosidad: {nubes}%

👁 Visibilidad: {vis} km

🌦 Condicion: {clima_desc}

🌅 Amanecer: {amanecer}
🌇 Atardecer: {atardecer}

{luna}

📡 Coordenadas
Lat {lat}
Lon {lon}

🗺 UTM Zona {zone}
X {x}
Y {y}

🛰 Mapa
https://maps.google.com/?q={lat},{lon}
"""

    return respuesta


# ---------------------------
# COMANDO TEXTO
# ---------------------------
async def clima(update: Update, context: ContextTypes.DEFAULT_TYPE):

    texto = update.message.text.strip()

    lat = None
    lon = None

    # detectar MGRS
    if len(texto) > 10 and texto[0].isdigit():

        lat, lon = mgrs_a_latlon(texto)

        if lat is None:

            await update.message.reply_text("❌ Coordenada MGRS invalida")
            return

    # detectar LAT LON
    elif " " in texto:

        try:

            lat, lon = map(float,texto.split())

        except:

            pass

    # ciudad
    if lat is None:

        url = f"https://api.openweathermap.org/data/2.5/weather?q={texto}&appid={API_KEY}&units=metric&lang=es"

        data = requests.get(url).json()

        if data.get("cod") != 200:

            await update.message.reply_text("❌ Ciudad no encontrada")
            return

        lat = data["coord"]["lat"]
        lon = data["coord"]["lon"]

    data = obtener_clima(lat,lon)

    respuesta = construir_reporte(data,lat,lon)

    await update.message.reply_text(respuesta)


# ---------------------------
# UBICACION TELEGRAM
# ---------------------------
async def ubicacion(update: Update, context: ContextTypes.DEFAULT_TYPE):

    lat = update.message.location.latitude
    lon = update.message.location.longitude

    data = obtener_clima(lat,lon)

    respuesta = construir_reporte(data,lat,lon)

    await update.message.reply_text(respuesta)


# ---------------------------
# BOT
# ---------------------------

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(MessageHandler(filters.TEXT, clima))
app.add_handler(MessageHandler(filters.LOCATION, ubicacion))

print("🛰 BOT METEOROLOGICO TACTICO ONLINE")

app.run_polling()
