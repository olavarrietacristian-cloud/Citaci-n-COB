import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import urllib.parse

# --- CONFIGURACIÓN Y CONSTANTES ---
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
    7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
}

def numero_a_emoji(numero):
    emojis = {"0": "0️⃣", "1": "1️⃣", "2": "2️⃣", "3": "3️⃣", "4": "4️⃣", 
              "5": "5️⃣", "6": "6️⃣", "7": "7️⃣", "8": "8️⃣", "9": "9️⃣"}
    return "".join(emojis.get(d, d) for d in str(numero))

def obtener_hora_dt(valor):
    if pd.isna(valor): return None
    try:
        if isinstance(valor, str):
            try: return datetime.strptime(valor.strip(), "%H:%M:%S")
            except: return datetime.strptime(valor.strip(), "%H:%M")
        elif isinstance(valor, (datetime, pd.Timestamp)): return valor
        else: return datetime.combine(datetime.today(), valor)
    except: return None

def crear_boton_whatsapp(mensaje_texto):
    """Genera un botón HTML para abrir WhatsApp en el celular con el texto pre-cargado."""
    mensaje_codificado = urllib.parse.quote(mensaje_texto)
    enlace = f"whatsapp://send?text={mensaje_codificado}"
    html_boton = f"""
    <a href="{enlace}" target="_blank" style="
        display: block; 
        padding: 12px; 
        background-color: #25D366; 
        color: white; 
        text-align: center; 
        text-decoration: none; 
        border-radius: 8px; 
        font-weight: bold;
        font-family: sans-serif;
        margin-top: 10px;">
        📲 Enviar a WhatsApp
    </a>
    """
    st.markdown(html_boton, unsafe_allow_html=True)

# --- INTERFAZ STREAMLIT ---
st.set_page_config(page_title="Generador de Citaciones", page_icon="🚚", layout="centered")

st.title("🚚 Generador de Citaciones")
st.markdown("---")

# 1. Carga de Archivo
st.subheader("1. Archivo Base (Excel/CSV)")
archivo_subido = st.file_uploader("Selecciona el archivo de rutas", type=["xlsx", "xls", "csv"])

# 2. Generación
st.subheader("2. Generación de Mensajes")

col1, col2 = st.columns(2)

with col1:
    btn_generar = st.button("⚙️ GENERAR", use_container_width=True, type="primary")

with col2:
    hora_reunion = st.text_input("Hora Reunión Lunes", placeholder="08:30")
    btn_lunes = st.button("📢 CITACIÓN LUNES", use_container_width=True)

# --- LÓGICA DE PROCESAMIENTO ---

if btn_generar:
    if archivo_subido is not None:
        try:
            if archivo_subido.name.endswith('.csv'):
                df = pd.read_csv(archivo_subido)
            else:
                df = pd.read_excel(archivo_subido)
            
            df.columns = [str(c).strip() for c in df.columns]
            col_origen = 'ORIGEN'
            col_conductor = 'CONDUCTOR'
            col_hora_carga = 'HORA CARGA'
            col_vuelta = df.columns[-1] 
            col_asistente_key = [c for c in df.columns if 'ASISTENTE' in str(c).upper()][0]
            col_patente_key = [c for c in df.columns if 'PATENTE' in str(c).upper()][0]

            df[col_vuelta] = df[col_vuelta].astype(str).str.strip().str.upper()
            df_v1 = df[df[col_vuelta] == 'V1'].copy()

            if df_v1.empty:
                st.error("❌ No se encontraron filas con vuelta 'V1'.")
            else:
                df_v1[col_asistente_key] = df_v1[col_asistente_key].fillna('')
                df_v1[col_patente_key] = df_v1[col_patente_key].fillna('S/P')

                fecha_manana = datetime.now() + timedelta(days=1)
                nombre_dia = DIAS_SEMANA[fecha_manana.weekday()].capitalize()
                nombre_mes = MESES[fecha_manana.month].capitalize()
                fecha_texto = f"{nombre_dia} {fecha_manana.day} de {nombre_mes}"
                emoji_dia = numero_a_emoji(fecha_manana.day)

                mensaje = "Buenas tardes equipo 👋\n\n"
                mensaje += f"{emoji_dia} *Citación para mañana {fecha_texto}*\n\n"
                mensaje += "⚠️ *IMPORTANTE:* Se solicita encarecidamente respetar los horarios de presentación y los vehículos asignados. Esto es fundamental para lograr una operación fluida y sin retrasos.\n\n"
                mensaje += "--------------------------------\n\n"

                df_v1['Origen_Norm'] = df_v1[col_origen].astype(str).str.strip().str.upper()
                mask_mersan = df_v1['Origen_Norm'].str.contains("MERSAN")
                df_mersan = df_v1[mask_mersan]
                df_otros = df_v1[~mask_mersan].sort_values(by=col_origen)

                def generar_texto_bloque(dataset, es_mersan_bloque=False):
                    texto = ""
                    for origen, datos in dataset.groupby(col_origen):
                        texto += f"📍 *{origen}*\n------------------\n"
                        for _, fila in datos.iterrows():
                            conductor = fila[col_conductor]
                            asistente = fila[col_asistente_key]
                            patente = fila[col_patente_key]
                            txt_asistente = f" / *{asistente}*" if asistente and str(asistente).strip() != "" else ""
                            linea_base = f"🚛 *{conductor}*{txt_asistente} - *{patente}*\n"
                            
                            if es_mersan_bloque:
                                linea_horario = "🕒 Presentación: 07:00 hrs\n\n"
                            else:
                                hora_obj = obtener_hora_dt(fila[col_hora_carga])
                                if hora_obj:
                                    hora_carga_fmt = hora_obj.strftime('%H:%M')
                                    origen_upper = str(origen).upper()
                                    if any(x in origen_upper for x in ["SAN ANTONIO", "VALPARAÍSO", "VALPARAISO"]):
                                        hora_pres = (hora_obj - timedelta(hours=2)).strftime('%H:%M')
                                    else:
                                        hora_pres = (hora_obj - timedelta(hours=1)).strftime('%H:%M')
                                    linea_horario = f"🕒 Presentación MERSAN: {hora_pres} hrs | Carga: {hora_carga_fmt} hrs\n\n"
                                else:
                                    linea_horario = "🕒 Hora por confirmar\n\n"
                            texto += linea_base + linea_horario
                    return texto

                mensaje += generar_texto_bloque(df_otros)
                mensaje += generar_texto_bloque(df_mersan, es_mersan_bloque=True)
                
                mensaje += "Que tengan un excelente descanso!"

                st.success("✅ Mensaje generado")
                st.text_area("Revisa el mensaje:", mensaje, height=300)
                
                # Botón nativo de WhatsApp
                crear_boton_whatsapp(mensaje)

        except Exception as e:
            st.error(f"❌ Error al procesar: {e}")
    else:
        st.warning("⚠️ Sube un archivo primero.")

if btn_lunes:
    if not hora_reunion:
        st.error("❌ Ingresa la hora de la reunión primero.")
    else:
        fecha_actual = datetime.now()
        dias_para_lunes = (0 - fecha_actual.weekday()) % 7
        if dias_para_lunes == 0: dias_para_lunes = 7 
        fecha_lunes = fecha_actual + timedelta(days=dias_para_lunes)
        nombre_mes = MESES[fecha_lunes.month]
        fecha_texto = f"Lunes {fecha_lunes.day} de {nombre_mes}"
        emoji_dia = numero_a_emoji(fecha_lunes.day)

        mensaje_lunes = "Buenas tardes equipo 👋\n\n"
        mensaje_lunes += f"{emoji_dia} *Citación para el {fecha_texto}*\n\n"
        mensaje_lunes += "⚠️ *COMUNICADO IMPORTANTE:*\n\n"
        mensaje_lunes += f"Se informa a todo el personal que el día {fecha_texto} están citados a una *REUNIÓN OBLIGATORIA* en las instalaciones de *MERSAN*.\n\n"
        mensaje_lunes += f"🕒 *Hora de presentación:* {hora_reunion} hrs.\n\n"
        mensaje_lunes += "La puntualidad y asistencia son de carácter obligatorio.\n¡Que tengan un excelente fin de semana!"
        
        st.success("✅ Citación de Lunes lista")
        st.text_area("Revisa el mensaje:", mensaje_lunes, height=200)
        
        # Botón nativo de WhatsApp
        crear_boton_whatsapp(mensaje_lunes)