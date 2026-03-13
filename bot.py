import ccxt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from ta.momentum import RSIIndicator
from ta.trend import SMAIndicator
import time

class MLTradingBot:
    def __init__(self, api_key, api_secret, max_capital, markets):
        # Conexión a Kraken Futures
        self.exchange = ccxt.krakenfutures({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True
        })
        self.max_capital = max_capital
        self.markets = markets
        self.is_running = False
        self.logs = []
        # Definición del modelo ML descrito en el video
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        
    def log(self, msg):
        timestamp = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
        self.logs.append(f"[{timestamp}] {msg}")
        
    def fetch_data(self, symbol):
        # Descargar datos históricos (Velas de 1 hora)
        ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe='1h', limit=500)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
        
    def prepare_features(self, df):
        # 1. Feature Engineering: RSI y Diferencia de Medias Móviles
        df['rsi'] = RSIIndicator(close=df['close'], window=14).rsi()
        sma_short = SMAIndicator(close=df['close'], window=10).sma_indicator()
        sma_long = SMAIndicator(close=df['close'], window=30).sma_indicator()
        df['sma_diff'] = sma_short - sma_long
        
        # 2. Variable Objetivo (Target): 1 si el precio sube en el siguiente periodo, 0 si baja [00:04:11]
        df['target'] = (df['close'].shift(-1) > df['close']).astype(int)
        
        df = df.dropna()
        return df
        
    def train_model(self, symbol):
        self.log(f"Entrenando Random Forest para {symbol}...")
        df = self.fetch_data(symbol)
        df = self.prepare_features(df)
        
        features = ['rsi', 'sma_diff']
        X = df[features]
        y = df['target']
        
        # Entrenamiento sin mezclar datos temporales (Shuffle=False) [00:04:45]
        self.model.fit(X, y)
        self.log(f"Modelo entrenado para {symbol}.")
        
    def predict_signal(self, symbol):
        df = self.fetch_data(symbol)
        df = self.prepare_features(df)
        last_row = df.iloc[-1:]
        X = last_row[['rsi', 'sma_diff']]
        prediction = self.model.predict(X)[0]
        return prediction # Retorna 1 (Compra) o 0 (Venta/Nada)
        
    def execute_trade(self, symbol, signal):
        # Lógica de ejecución
        if signal == 1:
            self.log(f"🟢 Señal ALCISTA detectada para {symbol}. Calculando tamaño de posición...")
            # Aquí iría tu orden real. Ej: 
            # size = self.max_capital / current_price
            # self.exchange.create_market_buy_order(symbol, size)
        else:
            self.log(f"🔴 Señal BAJISTA/NEUTRAL para {symbol}. Sin posición abierta.")

    def run(self):
        self.is_running = True
        self.log("Iniciando Bot Cuantitativo...")
        try:
            # Fase 1: Entrenamiento
            for symbol in self.markets:
                self.train_model(symbol)
                
            # Fase 2: Ejecución en bucle
            while self.is_running:
                for symbol in self.markets:
                    signal = self.predict_signal(symbol)
                    self.execute_trade(symbol, signal)
                time.sleep(3600) # Re-evaluar cada 1 hora
        except Exception as e:
            self.log(f"Error crítico: {str(e)}")
            self.is_running = False
            
    def stop(self):
        self.is_running = False
        self.log("Bot detenido manualmente por el usuario.")
