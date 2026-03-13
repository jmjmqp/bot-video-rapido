import streamlit as st
import threading
from bot import MLTradingBot
import plotly.graph_objects as go
import time

# Configuración del Dashboard
st.set_page_config(page_title="Dashboard Quant Bot", layout="wide")

# Inicializar estados de sesión
if 'bot' not in st.session_state:
    st.session_state.bot = None
if 'bot_thread' not in st.session_state:
    st.session_state.bot_thread = None

st.title("🤖 Dashboard Cuantitativo - Kraken Futures")
st.markdown("Basado en estrategias de Machine Learning para predecir ineficiencias del mercado.")

# Barra lateral para Inputs
with st.sidebar:
    st.header("🔑 Credenciales")
    api_key = st.text_input("API Key (Kraken)", type="password")
    api_secret = st.text_input("API Secret (Kraken)", type="password")
    
    st.header("⚙️ Gestión de Capital")
    max_capital = st.number_input("Capital Máximo a Invertir ($)", min_value=10, value=500)
    
    st.header("📊 Mercados (Multiselección)")
    markets = st.multiselect(
        "Selecciona los pares a operar:",
        ["BTC/USD:USD", "ETH/USD:USD", "SOL/USD:USD", "XRP/USD:USD"],
        default=["BTC/USD:USD"]
    )
    
    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        start_btn = st.button("▶️ Iniciar", type="primary", use_container_width=True)
    with col2:
        stop_btn = st.button("⏹️ Detener", use_container_width=True)

# Lógica de Botones
if start_btn:
    if not api_key or not api_secret:
        st.error("⚠️ Debes introducir las credenciales de la API.")
    elif not markets:
        st.error("⚠️ Selecciona al menos un mercado para operar.")
    else:
        if st.session_state.bot is None or not st.session_state.bot.is_running:
            st.session_state.bot = MLTradingBot(api_key, api_secret, max_capital, markets)
            st.session_state.bot_thread = threading.Thread(target=st.session_state.bot.run)
            st.session_state.bot_thread.start()
            st.success("Bot iniciado y analizando mercados.")

if stop_btn:
    if st.session_state.bot and st.session_state.bot.is_running:
        st.session_state.bot.stop()
        st.warning("Bot detenido correctamente.")

# Layout Principal (Gráficas y Logs)
col_chart, col_logs = st.columns([2, 1])

with col_chart:
    st.subheader("Gráfica de Mercado Principal")
    if st.session_state.bot and markets:
        try:
            # Mostramos la gráfica del primer mercado seleccionado
            df = st.session_state.bot.fetch_data(markets[0])
            fig = go.Figure(data=[go.Candlestick(x=df['timestamp'],
                            open=df['open'], high=df['high'],
                            low=df['low'], close=df['close'])])
            fig.update_layout(title=f"Acción del Precio - {markets[0]}", xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.info("Conectando con el exchange y renderizando gráfica...")
    else:
        st.info("Introduce tus APIs e inicia el bot para ver las gráficas de mercado en vivo.")

with col_logs:
    st.subheader("Console Logs")
    log_container = st.empty()
    
    # Bucle para actualizar la consola de logs en vivo en la interfaz
    if st.session_state.bot:
        logs = "\n".join(st.session_state.bot.logs[::-1])
        log_container.text_area("Registro de actividad", value=logs, height=450)
    else:
        log_container.text_area("Registro de actividad", value="Sistema en espera...", height=450)
