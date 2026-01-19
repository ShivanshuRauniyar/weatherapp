from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
import os
import requests
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
import json
import openai
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pickle

# Load environment variables
load_dotenv()

# Configure paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'public', 'static')
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')

# Create directories if they don't exist
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, 'css'), exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, 'js'), exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, 'images'), exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

app = Flask(__name__, 
    static_folder=STATIC_DIR,
    static_url_path='/static',
    template_folder=TEMPLATES_DIR)
CORS(app)

# API Keys from environment variables
OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY', '9685f38713234d8851954d583ec9de70')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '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')
openai.api_key = OPENAI_API_KEY

# API URLs
BASE_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
AIR_QUALITY_URL = "http://api.openweathermap.org/data/2.5/air_pollution"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

# File paths
WEATHER_DATA_FILE = "weather_data.json"
PREDICTION_MODELS_FILE = "prediction_models.pkl"

# Initialize global variables
temperature_data = {}
weather_data = {}

# ML Models
class WeatherPredictor:
    def __init__(self):
        self.precipitation_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.temperature_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.humidity_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.windspeed_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.is_trained = False
        
    def train_models(self, X, y_precip, y_temp, y_humidity, y_windspeed):
        if len(X) < 2:
            return
            
        try:
            self.precipitation_model.fit(X, y_precip)
            self.temperature_model.fit(X, y_temp)
            self.humidity_model.fit(X, y_humidity)
            self.windspeed_model.fit(X, y_windspeed)
            self.is_trained = True
            
            # Save models
            with open(PREDICTION_MODELS_FILE, 'wb') as f:
                pickle.dump({
                    'precipitation': self.precipitation_model,
                    'temperature': self.temperature_model,
                    'humidity': self.humidity_model,
                    'windspeed': self.windspeed_model,
                    'is_trained': self.is_trained
                }, f)
        except Exception as e:
            print(f"Training error: {e}")
        
    def predict(self, features, model_type):
        if not self.is_trained or features is None:
            return None
            
        try:
            if model_type == 'precipitation':
                return self.precipitation_model.predict([features])[0]
            elif model_type == 'temperature':
                return self.temperature_model.predict([features])[0]
            elif model_type == 'humidity':
                return self.humidity_model.predict([features])[0]
            elif model_type == 'windspeed':
                return self.windspeed_model.predict([features])[0]
        except:
            return None

# Initialize predictor
predictor = WeatherPredictor()

# Try to load saved models
try:
    if os.path.exists(PREDICTION_MODELS_FILE):
        with open(PREDICTION_MODELS_FILE, 'rb') as f:
            models = pickle.load(f)
            predictor.precipitation_model = models['precipitation']
            predictor.temperature_model = models['temperature']
            predictor.humidity_model = models['humidity']
            predictor.windspeed_model = models['windspeed']
            predictor.is_trained = models['is_trained']
except:
    pass

def load_data():
    """Load weather data from file"""
    if os.path.exists(WEATHER_DATA_FILE):
        try:
            with open(WEATHER_DATA_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_data(data):
    """Save weather data to file"""
    with open(WEATHER_DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_wind_direction(degrees):
    """Convert wind degrees to cardinal direction"""
    if degrees is None:
        return "unknown direction"
    directions = ['North', 'North-East', 'East', 'South-East', 
                 'South', 'South-West', 'West', 'North-West']
    index = round(degrees / 45) % 8
    return directions[index]

def get_aqi_description(aqi):
    """Get AQI description"""
    descriptions = {
        1: "Good",
        2: "Fair",
        3: "Moderate",
        4: "Poor",
        5: "Very Poor"
    }
    return descriptions.get(aqi, "Unknown")

def get_aqi_color(aqi):
    """Get AQI color"""
    colors = {
        1: "#00e400",  # Green
        2: "#ffff00",  # Yellow
        3: "#ff7e00",  # Orange
        4: "#ff0000",  # Red
        5: "#8f3f97"   # Purple
    }
    return colors.get(aqi, "#666666")

# Routes
@app.route('/')
def index():
    """Serve main index page"""
    return render_template('index.html')

@app.route('/advanced_prediction')
def advanced_prediction_page():
    """Serve advanced prediction page"""
    city = request.args.get('city', 'London')
    return render_template('advanced_prediction.html', city=city)

@app.route('/map')
def map_page():
    """Serve map page"""
    return render_template('map.html')

@app.route('/visualization')
def visualization_page():
    """Serve visualization page"""
    city = request.args.get('city', 'Hyderabad')
    return render_template('visualization.html', city=city)

@app.route('/weather_prediction')
def weather_prediction_page():
    """Serve weather prediction page"""
    city = request.args.get('city', 'London')
    return render_template('weather_prediction.html', city=city)

# API Routes
@app.route('/api/weather', methods=['POST'])
def get_weather():
    """Get weather data for a city or coordinates"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
        
        params = {
            'units': 'metric',
            'appid': OPENWEATHER_API_KEY,
            'lang': 'en'
        }
        
        if 'city' in data:
            params['q'] = data['city'].strip()
        elif 'lat' in data and 'lon' in data:
            params['lat'] = data['lat']
            params['lon'] = data['lon']
        else:
            return jsonify({"success": False, "error": "Provide city or coordinates"}), 400
        
        # Get weather data
        weather_response = requests.get(BASE_WEATHER_URL, params=params)
        weather_response.raise_for_status()
        weather_data = weather_response.json()
        
        # Get coordinates
        lat = weather_data['coord']['lat']
        lon = weather_data['coord']['lon']
        
        # Get air quality data
        aqi_response = requests.get(AIR_QUALITY_URL, params={
            'lat': lat,
            'lon': lon,
            'appid': OPENWEATHER_API_KEY
        })
        
        # Get forecast data
        forecast_response = requests.get(FORECAST_URL, params={
            'lat': lat,
            'lon': lon,
            'appid': OPENWEATHER_API_KEY,
            'units': 'metric',
            'cnt': 40
        })
        
        # Process responses
        aqi_data = aqi_response.json() if aqi_response.status_code == 200 else None
        forecast_data = forecast_response.json() if forecast_response.status_code == 200 else None
        
        # Process current data
        current_data = {
            'temp': round(weather_data['main']['temp']),
            'feels_like': round(weather_data['main']['feels_like']),
            'condition': weather_data['weather'][0]['main'],
            'description': weather_data['weather'][0]['description'].capitalize(),
            'humidity': weather_data['main']['humidity'],
            'wind_speed': weather_data['wind']['speed'],
            'pressure': weather_data['main']['pressure'],
            'icon': weather_data['weather'][0]['icon'],
            'city': weather_data['name'],
            'country': weather_data['sys']['country']
        }
        
        # Process AQI data
        aqi_info = None
        pollutants = None
        if aqi_data and 'list' in aqi_data and len(aqi_data['list']) > 0:
            aqi_info = aqi_data['list'][0]['main']['aqi']
            pollutants = aqi_data['list'][0]['components']
        
        # Process forecast data for precipitation
        precipitation_data = {'tonight_total': 0, 'hourly': [], 'prediction_method': 'api'}
        if forecast_data and 'list' in forecast_data:
            tonight_total = 0
            for item in forecast_data['list'][:4]:  # Next 12 hours
                precip = item.get('rain', {}).get('3h', 0) if 'rain' in item else 0
                tonight_total += precip
                
                time = datetime.fromtimestamp(item['dt'])
                precipitation_data['hourly'].append({
                    'time': time.strftime('%I%p').lstrip('0'),
                    'amount': precip,
                    'probability': item.get('pop', 0) * 100
                })
            precipitation_data['tonight_total'] = round(tonight_total, 1)
        
        # Save weather data for ML training
        stored_weather_data = load_data()
        city_key = data.get('city', 'unknown').lower()
        if city_key not in stored_weather_data:
            stored_weather_data[city_key] = []
        
        current_entry = {
            'timestamp': datetime.now().isoformat(),
            'temp': current_data['temp'],
            'humidity': current_data['humidity'],
            'windspeed': current_data['wind_speed'],
            'pressure': current_data['pressure'],
            'aqi': aqi_info,
            'precipitation': precipitation_data['tonight_total']
        }
        
        stored_weather_data[city_key].append(current_entry)
        stored_weather_data[city_key] = stored_weather_data[city_key][-10:]  # Keep last 10 entries
        save_data(stored_weather_data)
        
        # Train ML models if we have enough data
        city_data = stored_weather_data.get(city_key, [])
        if len(city_data) >= 5:
            try:
                X = []
                y_precip = []
                y_temp = []
                y_humidity = []
                y_windspeed = []
                
                for i in range(len(city_data) - 1):
                    d = city_data[i]
                    next_d = city_data[i + 1]
                    
                    hour = datetime.fromisoformat(d['timestamp']).hour
                    features = [d['temp'], d['humidity'], d['pressure'], d['windspeed'], hour]
                    
                    X.append(features)
                    y_precip.append(next_d['precipitation'])
                    y_temp.append(next_d['temp'])
                    y_humidity.append(next_d['humidity'])
                    y_windspeed.append(next_d['windspeed'])
                
                if X and y_precip:
                    predictor.train_models(X, y_precip, y_temp, y_humidity, y_windspeed)
            except Exception as e:
                print(f"ML training error: {e}")
        
        # Prepare comprehensive response
        response_data = {
            "success": True,
            "current": current_data,
            "precipitation": precipitation_data,
            "aqi": {
                "value": aqi_info,
                "description": get_aqi_description(aqi_info) if aqi_info else "Unknown",
                "color": get_aqi_color(aqi_info) if aqi_info else "#666666"
            },
            "pollutants": pollutants,
            "name": weather_data['name'],
            "wind": {
                "speed": weather_data['wind']['speed'],
                "deg": weather_data['wind'].get('deg', 0),
                "direction": get_wind_direction(weather_data['wind'].get('deg', 0))
            },
            "coord": {
                "lat": lat,
                "lon": lon
            }
        }
        
        return jsonify(response_data)
        
    except requests.exceptions.HTTPError as e:
        error_msg = "City not found" if e.response.status_code == 404 else "Weather service error"
        return jsonify({"success": False, "error": error_msg}), 400
    except Exception as e:
        print(f"Error in get_weather: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/voice-assistant', methods=['POST'])
def voice_assistant():
    """Handle voice assistant queries"""
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({"success": False, "error": "No query provided"}), 400
        
        query = data['query'].lower()
        city = data.get('city', 'London')
        
        # Get current weather for the city
        weather_response = requests.get(BASE_WEATHER_URL, params={
            'q': city,
            'units': 'metric',
            'appid': OPENWEATHER_API_KEY,
            'lang': 'en'
        })
        
        if weather_response.status_code != 200:
            return jsonify({"success": False, "error": "Could not fetch weather data"}), 400
        
        weather_data = weather_response.json()
        
        # Simple response logic based on query
        temp = weather_data['main']['temp']
        condition = weather_data['weather'][0]['description']
        humidity = weather_data['main']['humidity']
        wind_speed = weather_data['wind']['speed']
        
        response = f"In {city}, it's currently {temp}°C with {condition}. "
        response += f"Humidity is {humidity}% and wind speed is {wind_speed} m/s."
        
        # Add some conversational responses
        if "rain" in query:
            response += " You might want to carry an umbrella."
        elif "cold" in query or "temperature" in query:
            if temp < 10:
                response += " It's quite cold, dress warmly!"
            elif temp < 20:
                response += " It's mild outside."
            else:
                response += " It's warm outside."
        elif "wind" in query:
            if wind_speed > 10:
                response += " It's quite windy today."
            else:
                response += " The wind is calm."
        
        return jsonify({
            "success": True,
            "response": response,
            "speech": response
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/predict-temperature', methods=['POST'])
def predict_temperature():
    """Predict temperature for next day"""
    try:
        data = request.get_json()
        city = data.get('city', 'London')
        
        # Get historical data for the city
        stored_data = load_data()
        city_data = stored_data.get(city.lower(), [])
        
        if len(city_data) < 3:
            return jsonify({
                "success": False,
                "error": "Not enough historical data for prediction"
            }), 400
        
        # Prepare data for linear regression
        temps = [entry['temp'] for entry in city_data[-5:]]  # Last 5 temperatures
        days = list(range(1, len(temps) + 1))
        
        # Train simple linear regression
        X = np.array(days).reshape(-1, 1)
        y = np.array(temps)
        
        model = LinearRegression()
        model.fit(X, y)
        
        # Predict next day
        next_day = len(days) + 1
        predicted_temp = model.predict([[next_day]])[0]
        
        return jsonify({
            "success": True,
            "predicted_temperature": round(float(predicted_temp), 1),
            "unit": "°C",
            "historical_temps": temps,
            "days": days
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/update-temperature', methods=['POST'])
def update_temperature():
    """Update temperature data for ML training"""
    try:
        data = request.get_json()
        city = data.get('city')
        temp = data.get('temp')
        
        if not city or temp is None:
            return jsonify({"success": False, "error": "City and temperature are required"}), 400

        # Initialize if not exists
        global temperature_data
        if city not in temperature_data:
            temperature_data[city] = []

        # Add new temperature data
        temperature_data[city].append({
            'timestamp': datetime.now().isoformat(),
            'temperature': float(temp)
        })
        
        # Keep only last 20 entries
        temperature_data[city] = temperature_data[city][-20:]
        
        return jsonify({"success": True, "message": "Temperature data updated"})
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/location-weather', methods=['GET'])
def location_weather():
    """Get weather for user's current location"""
    try:
        lat = request.args.get('lat')
        lon = request.args.get('lon')
        
        if not lat or not lon:
            return jsonify({"success": False, "error": "Latitude and longitude required"}), 400
        
        # Get weather data
        weather_response = requests.get(BASE_WEATHER_URL, params={
            'lat': lat,
            'lon': lon,
            'units': 'metric',
            'appid': OPENWEATHER_API_KEY,
            'lang': 'en'
        })
        
        weather_response.raise_for_status()
        weather_data = weather_response.json()
        
        # Get air quality
        aqi_response = requests.get(AIR_QUALITY_URL, params={
            'lat': lat,
            'lon': lon,
            'appid': OPENWEATHER_API_KEY
        })
        
        aqi_data = aqi_response.json() if aqi_response.status_code == 200 else None
        
        response = {
            "success": True,
            "current": {
                'temp': round(weather_data['main']['temp']),
                'feels_like': round(weather_data['main']['feels_like']),
                'condition': weather_data['weather'][0]['main'],
                'description': weather_data['weather'][0]['description'].capitalize(),
                'humidity': weather_data['main']['humidity'],
                'wind_speed': weather_data['wind']['speed'],
                'icon': weather_data['weather'][0]['icon'],
                'city': weather_data['name'],
                'country': weather_data['sys']['country']
            },
            "aqi": aqi_data['list'][0]['main']['aqi'] if aqi_data else None
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/generate-weather-speech', methods=['POST'])
def generate_weather_speech():
    """Generate natural language weather description"""
    try:
        data = request.get_json()
        if not data or 'weather_data' not in data:
            return jsonify({"success": False, "error": "Weather data required"}), 400

        weather = data['weather_data']
        
        # Simple speech generation without OpenAI
        if 'current' in weather:
            current = weather['current']
            speech = f"Current weather in {current.get('city', 'your location')}: "
            speech += f"{current.get('temp', 'unknown')} degrees Celsius. "
            speech += f"Conditions: {current.get('description', 'unknown')}. "
            speech += f"Humidity: {current.get('humidity', 'unknown')} percent. "
            speech += f"Wind speed: {current.get('wind_speed', 'unknown')} meters per second."
            
            if 'aqi' in weather and weather['aqi'] and 'value' in weather['aqi']:
                speech += f" Air quality is {weather['aqi'].get('description', 'unknown')}."
            
            return jsonify({
                "success": True,
                "speech_text": speech
            })
        else:
            return jsonify({"success": False, "error": "Invalid weather data"}), 400
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# Static file routes
@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('public/static', filename)

@app.route('/js/<path:filename>')
def serve_js(filename):
    """Serve JavaScript files"""
    return send_from_directory('public/static/js', filename)

@app.route('/css/<path:filename>')
def serve_css(filename):
    """Serve CSS files"""
    return send_from_directory('public/static/css', filename)

# Error handling
@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "error": "Route not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"success": False, "error": "Internal server error"}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=port, debug=True)