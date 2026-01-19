document.addEventListener('DOMContentLoaded', function() {
  // DOM Elements
  const elements = {
    cityInput: document.getElementById('cityInput'),
    searchBtn: document.getElementById('searchBtn'),
    voiceBtn: document.getElementById('voiceBtn'),
    locationBtn: document.getElementById('locationBtn'),
    weatherIcon: document.querySelector('.weather-icon'),
    temp: document.querySelector('.temp'),
    city: document.querySelector('.city'),
    humidity: document.querySelector('.humidity'),
    wind: document.querySelector('.wind'),
    aqiValue: document.getElementById('aqiValue'),
    aqiLevel: document.getElementById('aqiLevel'),
    aqiColor: document.getElementById('aqiColor'),
    errorMessage: document.querySelector('.error-message'),
    weatherTips: document.querySelector('.weather-tips'),
    advancedPredictionBtn: document.getElementById('advancedPredictionBtn'),
    visualizationBtn: document.getElementById('visualizationBtn'),
    mapBtn: document.getElementById('mapBtn'),
    voiceAssistantBtn: document.getElementById('voiceAssistantBtn'),
    voiceAssistantModal: document.getElementById('voiceAssistantModal'),
    voiceAssistantClose: document.getElementById('voiceAssistantClose'),
    voiceAssistantInput: document.getElementById('voiceAssistantInput'),
    voiceAssistantSend: document.getElementById('voiceAssistantSend'),
    voiceAssistantConversation: document.getElementById('voiceAssistantConversation')
  };

  // State
  let currentWeatherData = null;
  let speechSynthesis = window.speechSynthesis;
  let speechRecognition = null;

  // Initialize
  initVoiceRecognition();
  loadLastLocation();
  setupEventListeners();

  function setupEventListeners() {
    elements.searchBtn.addEventListener('click', searchWeather);
    elements.cityInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') searchWeather();
    });
    elements.voiceBtn.addEventListener('click', startVoiceSearch);
    elements.locationBtn.addEventListener('click', getLocationWeather);
    elements.advancedPredictionBtn.addEventListener('click', navigateToAdvancedPrediction);
    elements.visualizationBtn.addEventListener('click', navigateToVisualization);
    elements.mapBtn.addEventListener('click', navigateToMap);
    elements.voiceAssistantBtn.addEventListener('click', toggleVoiceAssistant);
    elements.voiceAssistantClose.addEventListener('click', toggleVoiceAssistant);
    elements.voiceAssistantSend.addEventListener('click', sendVoiceAssistantMessage);
    elements.voiceAssistantInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') sendVoiceAssistantMessage();
    });
  }

  function initVoiceRecognition() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      speechRecognition = new SpeechRecognition();
      speechRecognition.continuous = false;
      speechRecognition.interimResults = false;
      speechRecognition.lang = 'en-US';

      speechRecognition.onstart = () => {
        elements.voiceBtn.classList.add('listening');
        showMessage('Listening...', 'info');
      };

      speechRecognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        elements.cityInput.value = transcript;
        searchWeather();
      };

      speechRecognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        elements.voiceBtn.classList.remove('listening');
        showMessage('Voice recognition failed. Please try again.', 'error');
      };

      speechRecognition.onend = () => {
        elements.voiceBtn.classList.remove('listening');
      };
    } else {
      elements.voiceBtn.style.display = 'none';
      console.warn('Speech recognition not supported');
    }
  }

  function startVoiceSearch() {
    if (speechRecognition) {
      try {
        speechRecognition.start();
      } catch (error) {
        console.error('Failed to start speech recognition:', error);
      }
    } else {
      showMessage('Voice search not supported in your browser', 'error');
    }
  }

  async function searchWeather() {
    const city = elements.cityInput.value.trim();
    if (!city) {
      showMessage('Please enter a city name', 'error');
      return;
    }

    await fetchWeather({ city: city });
  }

  async function getLocationWeather() {
    if (!navigator.geolocation) {
      showMessage('Geolocation not supported', 'error');
      return;
    }

    showMessage('Getting your location...', 'info');

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          await fetchWeather({
            lat: position.coords.latitude,
            lon: position.coords.longitude
          });
          hideMessage();
        } catch (error) {
          showMessage('Failed to get location weather', 'error');
        }
      },
      (error) => {
        let errorMsg = 'Location access denied';
        if (error.code === error.POSITION_UNAVAILABLE) {
          errorMsg = 'Location information unavailable';
        } else if (error.code === error.TIMEOUT) {
          errorMsg = 'Location request timed out';
        }
        showMessage(errorMsg, 'error');
      },
      { timeout: 10000 }
    );
  }

  async function fetchWeather(params) {
    try {
      showMessage('Loading weather data...', 'info');

      const response = await fetch('/api/weather', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params)
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.error || 'Failed to fetch weather data');
      }

      updateWeatherUI(data);
      currentWeatherData = data;
      
      // Save last searched city
      localStorage.setItem('lastCity', data.current.city);
      
      hideMessage();
      
      // Get temperature prediction
      await getTemperaturePrediction(data.current.city);
      
    } catch (error) {
      console.error('Weather fetch error:', error);
      showMessage(error.message, 'error');
    }
  }

  function updateWeatherUI(data) {
    const current = data.current;
    const aqi = data.aqi;

    // Update basic info
    elements.city.textContent = `${current.city}, ${current.country}`;
    elements.temp.textContent = `${current.temp}°C`;
    elements.humidity.textContent = `${current.humidity}%`;
    elements.wind.textContent = `${(current.wind_speed * 3.6).toFixed(1)} km/h`;
    
    // Update weather icon
    const iconCode = current.icon;
    elements.weatherIcon.src = `https://openweathermap.org/img/wn/${iconCode}@2x.png`;
    elements.weatherIcon.alt = current.description;

    // Update AQI
    if (aqi && aqi.value) {
      elements.aqiValue.textContent = aqi.value;
      elements.aqiLevel.textContent = aqi.description;
      elements.aqiColor.style.backgroundColor = aqi.color;
      
      // Show weather tips based on AQI
      showWeatherTips(current.temp, current.condition, current.wind_speed, current.humidity, aqi.value);
    } else {
      elements.aqiValue.textContent = '--';
      elements.aqiLevel.textContent = 'No AQI data';
      elements.aqiColor.style.backgroundColor = '#666';
    }

    // Speak weather update
    speakWeatherUpdate(current, aqi);
  }

  async function getTemperaturePrediction(city) {
    try {
      const response = await fetch('/api/predict-temperature', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ city: city })
      });

      const data = await response.json();
      
      if (data.success) {
        showPredictionResult(data.predicted_temperature);
      }
    } catch (error) {
      console.error('Prediction error:', error);
    }
  }

  function showPredictionResult(predictedTemp) {
    const predictionContainer = document.querySelector('.prediction-container');
    const predictionResult = document.getElementById('predictionResult');
    
    if (predictedTemp) {
      predictionContainer.style.display = 'block';
      predictionResult.textContent = `Predicted temperature for tomorrow: ${predictedTemp}°C`;
    }
  }

  function showWeatherTips(temp, condition, windSpeed, humidity, aqi) {
    let tips = '<h3>Weather Tips</h3><ul>';
    
    // Temperature tips
    if (temp >= 30) {
      tips += '<li>Stay hydrated and avoid prolonged sun exposure</li>';
      tips += '<li>Wear lightweight, light-colored clothing</li>';
    } else if (temp <= 5) {
      tips += '<li>Dress in layers to stay warm</li>';
      tips += '<li>Protect exposed skin from cold</li>';
    }
    
    // Weather condition tips
    if (condition === 'Rain') {
      tips += '<li>Carry an umbrella or raincoat</li>';
      tips += '<li>Drive carefully on wet roads</li>';
    } else if (condition === 'Snow') {
      tips += '<li>Wear waterproof boots with good traction</li>';
      tips += '<li>Be cautious of icy conditions</li>';
    }
    
    // Wind tips
    if (windSpeed > 8) {
      tips += '<li>Secure loose outdoor items</li>';
      tips += '<li>Be cautious of flying debris</li>';
    }
    
    // AQI tips
    if (aqi >= 4) {
      tips += '<li>Limit outdoor activities due to poor air quality</li>';
      tips += '<li>Consider wearing a mask if going outside</li>';
    }
    
    tips += '</ul>';
    
    elements.weatherTips.innerHTML = tips;
    elements.weatherTips.style.display = 'block';
  }

  function speakWeatherUpdate(current, aqi) {
    if (!speechSynthesis) return;
    
    const message = `Current weather in ${current.city}: ${current.temp} degrees Celsius, 
                    ${current.description}. Humidity is ${current.humidity} percent. 
                    Wind speed is ${(current.wind_speed * 3.6).toFixed(1)} kilometers per hour.`;
    
    const utterance = new SpeechSynthesisUtterance(message);
    utterance.rate = 0.9;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    
    speechSynthesis.speak(utterance);
  }

  function loadLastLocation() {
    const lastCity = localStorage.getItem('lastCity');
    if (lastCity) {
      elements.cityInput.value = lastCity;
      searchWeather();
    }
  }

  function navigateToAdvancedPrediction() {
    const city = elements.city.textContent.split(',')[0];
    if (city && city !== 'City') {
      window.location.href = `/advanced_prediction?city=${encodeURIComponent(city)}`;
    } else {
      showMessage('Please search for a city first', 'error');
    }
  }

  function navigateToVisualization() {
    const city = elements.city.textContent.split(',')[0];
    if (city && city !== 'City') {
      window.location.href = `/visualization?city=${encodeURIComponent(city)}`;
    } else {
      showMessage('Please search for a city first', 'error');
    }
  }

  function navigateToMap() {
    window.location.href = '/map';
  }

  function toggleVoiceAssistant() {
    elements.voiceAssistantModal.classList.toggle('active');
  }

  async function sendVoiceAssistantMessage() {
    const message = elements.voiceAssistantInput.value.trim();
    if (!message) return;
    
    // Add user message
    addMessage(message, 'user');
    elements.voiceAssistantInput.value = '';
    
    try {
      const response = await fetch('/api/voice-assistant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: message,
          city: elements.city.textContent.split(',')[0]
        })
      });
      
      const data = await response.json();
      
      if (data.success) {
        addMessage(data.response, 'assistant');
        
        // Speak the response
        if (speechSynthesis && data.speech) {
          const utterance = new SpeechSynthesisUtterance(data.speech);
          utterance.rate = 0.9;
          speechSynthesis.speak(utterance);
        }
      } else {
        addMessage('Sorry, I encountered an error. Please try again.', 'assistant');
      }
    } catch (error) {
      console.error('Voice assistant error:', error);
      addMessage('Sorry, I\'m having trouble connecting. Please try again.', 'assistant');
    }
  }

  function addMessage(text, sender) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    messageDiv.textContent = text;
    
    elements.voiceAssistantConversation.appendChild(messageDiv);
    elements.voiceAssistantConversation.scrollTop = elements.voiceAssistantConversation.scrollHeight;
  }

  function showMessage(text, type = 'info') {
    elements.errorMessage.textContent = text;
    elements.errorMessage.style.display = 'block';
    
    // Set color based on type
    if (type === 'error') {
      elements.errorMessage.style.color = 'var(--danger)';
      elements.errorMessage.style.background = 'rgba(231, 76, 60, 0.1)';
    } else {
      elements.errorMessage.style.color = 'var(--info)';
      elements.errorMessage.style.background = 'rgba(26, 188, 156, 0.1)';
    }
    
    // Auto hide after 5 seconds for info messages
    if (type === 'info') {
      setTimeout(hideMessage, 5000);
    }
  }

  function hideMessage() {
    elements.errorMessage.style.display = 'none';
  }

  // Service Worker Registration
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js')
      .then(registration => {
        console.log('Service Worker registered with scope:', registration.scope);
      })
      .catch(error => {
        console.log('Service Worker registration failed:', error);
      });
  }
});