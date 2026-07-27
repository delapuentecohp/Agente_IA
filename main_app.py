
## 2. ARCHIVOS PYTHON

Ahora voy a crear los archivos .py principales:

### main_app.py

```python
"""
SuperMarket AI - Aplicación Principal de Streamlit
Agente Inteligente de Gestión de Inventario con RAG
"""

import streamlit as st
import pandas as pd
import os
from datetime import datetime
from ragTest import RAGAgent
from graficos import GeneradorGraficos
from reportes import GeneradorReportes

# Configuración de la página
st.set_page_config(
    page_title="SuperMarket AI - Gestión de Inventario",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicialización del estado de sesión
if 'rag_agent' not in st.session_state:
    st.session_state.rag_agent = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'inventario_df' not in st.session_state:
    st.session_state.inventario_df = None

def cargar_inventario():
    """Carga el archivo de inventario CSV"""
    try:
        df = pd.read_csv('inventario.csv')
        st.session_state.inventario_df = df
        return df
    except FileNotFoundError:
        st.error(" No se encontró el archivo inventario.csv")
        return None
    except Exception as e:
        st.error(f"❌ Error al cargar el inventario: {str(e)}")
        return None

def inicializar_rag():
    """Inicializa el agente RAG"""
    if st.session_state.inventario_df is not None:
        try:
            with st.spinner(" Inicializando agente inteligente..."):
                st.session_state.rag_agent = RAGAgent(st.session_state.inventario_df)
            st.success("✅ Agente RAG inicializado correctamente")
        except Exception as e:
            st.error(f"❌ Error al inicializar RAG: {str(e)}")

def mostrar_dashboard(df):
    """Muestra el dashboard principal"""
    st.title("📊 Dashboard de Inventario")
    
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    total_productos = len(df)
    total_stock = df['stock'].sum() if 'stock' in df.columns else 0
    valor_inventario = (df['stock'] * df['precio']).sum() if 'stock' in df.columns and 'precio' in df.columns else 0
    
    # Calcular productos con stock crítico
    stock_critico = 0
    if 'stock' in df.columns and 'stock_minimo' in df.columns:
        stock_critico = len(df[df['stock'] < df['stock_minimo']])
    
    with col1:
        st.metric("Total Productos", f"{total_productos}", delta=None)
    with col2:
        st.metric("Unidades en Stock", f"{total_stock:,}", delta=None)
    with col3:
        st.metric("Valor del Inventario", f"${valor_inventario:,.2f}", delta=None)
    with col4:
        st.metric("Productos con Stock Crítico", f"{stock_critico}", delta="-Alerta" if stock_critico > 0 else "✅")
    
    st.markdown("---")
    
    # Gráficos rápidos
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📦 Stock por Categoría")
        if 'categoria' in df.columns and 'stock' in df.columns:
            stock_por_categoria = df.groupby('categoria')['stock'].sum().sort_values(ascending=False)
            st.bar_chart(stock_por_categoria)
        else:
            st.warning("No hay datos de categoría disponibles")
    
    with col2:
        st.subheader("⚠️ Productos con Stock Bajo")
        if 'stock' in df.columns and 'stock_minimo' in df.columns:
            productos_bajos = df[df['stock'] < df['stock_minimo']].head(10)
            if not productos_bajos.empty:
                st.dataframe(
                    productos_bajos[['nombre', 'stock', 'stock_minimo', 'categoria']],
                    use_container_width=True
                )
            else:
                st.success("✅ Todos los productos tienen stock adecuado")
        else:
            st.warning("No hay datos de stock mínimo disponibles")
    
    # Tabla completa del inventario
    st.markdown("---")
    st.subheader("📋 Inventario Completo")
    
    # Filtros
    col1, col2 = st.columns(2)
    with col1:
        if 'categoria' in df.columns:
            categoria_filtro = st.multiselect(
                "Filtrar por categoría",
                options=df['categoria'].unique(),
                default=df['categoria'].unique()
            )
            df_filtrado = df[df['categoria'].isin(categoria_filtro)]
        else:
            df_filtrado = df
    
    with col2:
        mostrar_solo_criticos = st.checkbox("Mostrar solo productos con stock crítico")
        if mostrar_solo_criticos and 'stock' in df.columns and 'stock_minimo' in df.columns:
            df_filtrado = df_filtrado[df_filtrado['stock'] < df_filtrado['stock_minimo']]
    
    st.dataframe(df_filtrado, use_container_width=True)
    
    # Botón de descarga
    csv = df_filtrado.to_csv(index=False).encode('utf-8')
    st.download_button(
        label=" Descargar inventario filtrado (CSV)",
        data=csv,
        file_name=f'inventario_filtrado_{datetime.now().strftime("%Y%m%d")}.csv',
        mime='text/csv'
    )

def mostrar_consulta_rag():
    """Muestra la interfaz de consulta RAG"""
    st.title("💬 Consulta Inteligente con IA")
    
    if st.session_state.rag_agent is None:
        st.warning("⚠️ El agente RAG no está inicializado. Cargue el inventario primero.")
        if st.button("🔄 Inicializar Agente RAG"):
            inicializar_rag()
        return
    
    st.markdown("""
    ### Haz preguntas sobre el inventario en lenguaje natural
    
    **Ejemplos:**
    - ¿Qué productos tienen stock menor a 10 unidades?
    - ¿Cuáles son los productos más caros?
    - Muéstrame el total de productos por categoría
    - ¿Qué productos necesito reabastecer?
    """)
    
    # Mostrar historial de chat
    for mensaje in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(mensaje["user"])
        with st.chat_message("assistant"):
            st.write(mensaje["assistant"])
    
    # Input de chat
    if pregunta := st.chat_input("Escribe tu pregunta aquí..."):
        # Agregar pregunta al historial
        st.session_state.chat_history.append({"user": pregunta})
        
        # Mostrar pregunta
        with st.chat_message("user"):
            st.write(pregunta)
        
        # Obtener respuesta del agente RAG
        with st.chat_message("assistant"):
            with st.spinner("🤔 Procesando tu consulta..."):
                try:
                    respuesta = st.session_state.rag_agent.consultar(pregunta)
                    st.write(respuesta)
                    st.session_state.chat_history[-1]["assistant"] = respuesta
                except Exception as e:
                    st.error(f"❌ Error al procesar la consulta: {str(e)}")
                    st.session_state.chat_history[-1]["assistant"] = f"Error: {str(e)}"
    
    # Botón para limpiar historial
    if st.button("️ Limpiar historial de chat"):
        st.session_state.chat_history = []
        st.rerun()

def mostrar_graficos():
    """Muestra la sección de gráficos"""
    st.title("📈 Visualización de Datos")
    
    if st.session_state.inventario_df is None:
        st.warning("️ No hay inventario cargado. Cargue el inventario primero.")
        if st.button("🔄 Cargar Inventario"):
            cargar_inventario()
        return
    
    df = st.session_state.inventario_df
    generador = GeneradorGraficos(df)
    
    # Selector de tipo de gráfico
    tipo_grafico = st.selectbox(
        "Selecciona el tipo de gráfico",
        [
            "Stock por Categoría",
            "Productos con Stock Crítico",
            "Distribución de Precios",
            "Top 10 Productos por Stock",
            "Valor del Inventario por Categoría"
        ]
    )
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if tipo_grafico == "Stock por Categoría":
            st.subheader("📦 Stock por Categoría")
            if 'categoria' in df.columns and 'stock' in df.columns:
                fig = generador.grafico_stock_por_categoria()
                st.pyplot(fig)
            else:
                st.warning("No hay datos de categoría o stock disponibles")
        
        elif tipo_grafico == "Productos con Stock Crítico":
            st.subheader("️ Productos con Stock Crítico")
            if 'stock' in df.columns and 'stock_minimo' in df.columns:
                fig = generador.grafico_stock_critico()
                st.pyplot(fig)
            else:
                st.warning("No hay datos de stock mínimo disponibles")
        
        elif tipo_grafico == "Distribución de Precios":
            st.subheader(" Distribución de Precios")
            if 'precio' in df.columns:
                fig = generador.grafico_distribucion_precios()
                st.pyplot(fig)
            else:
                st.warning("No hay datos de precio disponibles")
        
        elif tipo_grafico == "Top 10 Productos por Stock":
            st.subheader(" Top 10 Productos por Stock")
            if 'stock' in df.columns and 'nombre' in df.columns:
                fig = generador.grafico_top_productos_stock()
                st.pyplot(fig)
            else:
                st.warning("No hay datos de stock o nombre disponibles")
        
        elif tipo_grafico == "Valor del Inventario por Categoría":
            st.subheader(" Valor del Inventario por Categoría")
            if 'categoria' in df.columns and 'stock' in df.columns and 'precio' in df.columns:
                fig = generador.grafico_valor_inventario_categoria()
                st.pyplot(fig)
            else:
                st.warning("No hay datos suficientes disponibles")
    
    with col2:
        st.markdown("### 💾 Guardar Gráfico")
        if st.button("💾 Descargar PNG"):
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            nombre_archivo = f"grafico_{timestamp}.png"
            
            # Crear carpeta si no existe
            os.makedirs("pruebas_resultados", exist_ok=True)
            ruta_completa = os.path.join("pruebas_resultados", nombre_archivo)
            
            # Guardar el último gráfico generado
            try:
                generador.guardar_ultimo_grafico(ruta_completa)
                st.success(f"✅ Gráfico guardado en: {ruta_completa}")
            except Exception as e:
                st.error(f"Error al guardar: {str(e)}")

def mostrar_reportes():
    """Muestra la sección de reportes"""
    st.title(" Generación de Reportes")
    
    if st.session_state.inventario_df is None:
        st.warning("⚠️ No hay inventario cargado. Cargue el inventario primero.")
        if st.button("🔄 Cargar Inventario"):
            cargar_inventario()
        return
    
    df = st.session_state.inventario_df
    generador_reportes = GeneradorReportes(df)
    
    st.markdown("""
    ### Tipos de Reportes Disponibles
    
    - **Reporte de Reabastecimiento**: Identifica productos que necesitan reposición
    - **Análisis de Inventario**: Resumen completo del estado del inventario
    - **Productos Críticos**: Lista detallada de productos con stock bajo
    """)
    
    tipo_reporte = st.selectbox(
        "Selecciona el tipo de reporte",
        [
            "Reporte de Reabastecimiento",
            "Análisis Completo de Inventario",
            "Productos Críticos"
        ]
    )
    
    # Parámetros adicionales
    st.markdown("---")
    st.subheader("️ Configuración del Reporte")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if 'stock_minimo' in df.columns:
            stock_minimo_personalizado = st.number_input(
                "Stock mínimo de alerta",
                min_value=0,
                value=int(df['stock_minimo'].mean()) if not df['stock_minimo'].empty else 10
            )
        else:
            stock_minimo_personalizado = st.number_input("Stock mínimo de alerta", min_value=0, value=10)
    
    with col2:
        categorias_incluir = st.multiselect(
            "Categorías a incluir",
            options=df['categoria'].unique() if 'categoria' in df.columns else [],
            default=df['categoria'].unique() if 'categoria' in df.columns else []
        )
    
    if st.button("📊 Generar Reporte", type="primary"):
        with st.spinner("Generando reporte..."):
            try:
                # Crear carpeta si no existe
                os.makedirs("pruebas_resultados", exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                
                if tipo_reporte == "Reporte de Reabastecimiento":
                    nombre_archivo = f"reporte_reabastecimiento_{timestamp}.xlsx"
                    ruta_completa = os.path.join("pruebas_resultados", nombre_archivo)
                    
                    # Generar reporte
                    generador_reportes.generar_reporte_reabastecimiento(
                        ruta_salida=ruta_completa,
                        stock_minimo=stock_minimo_personalizado
                    )
                    
                    st.success(f"✅ Reporte generado exitosamente")
                    st.info(f" Ubicación: {ruta_completa}")
                    
                    # Botón de descarga
                    with open(ruta_completa, "rb") as file:
                        st.download_button(
                            label="📥 Descargar Reporte Excel",
                            data=file,
                            file_name=nombre_archivo,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                
                elif tipo_reporte == "Análisis Completo de Inventario":
                    nombre_archivo = f"analisis_inventario_{timestamp}.xlsx"
                    ruta_completa = os.path.join("pruebas_resultados", nombre_archivo)
                    
                    generador_reportes.generar_analisis_completo(
                        ruta_salida=ruta_completa,
                        categorias=categorias_incluir if categorias_incluir else None
                    )
                    
                    st.success(f"✅ Reporte generado exitosamente")
                    st.info(f"📁 Ubicación: {ruta_completa}")
                    
                    with open(ruta_completa, "rb") as file:
                        st.download_button(
                            label="📥 Descargar Reporte Excel",
                            data=file,
                            file_name=nombre_archivo,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                
                elif tipo_reporte == "Productos Críticos":
                    nombre_archivo = f"productos_criticos_{timestamp}.xlsx"
                    ruta_completa = os.path.join("pruebas_resultados", nombre_archivo)
                    
                    generador_reportes.generar_reporte_productos_criticos(
                        ruta_salida=ruta_completa,
                        stock_minimo=stock_minimo_personalizado
                    )
                    
                    st.success(f"✅ Reporte generado exitosamente")
                    st.info(f"📁 Ubicación: {ruta_completa}")
                    
                    with open(ruta_completa, "rb") as file:
                        st.download_button(
                            label="📥 Descargar Reporte Excel",
                            data=file,
                            file_name=nombre_archivo,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                
            except Exception as e:
                st.error(f"❌ Error al generar el reporte: {str(e)}")

def main():
    """Función principal de la aplicación"""
    
    # Sidebar
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/shopping-cart.png", width=80)
        st.title("SuperMarket AI")
        st.markdown("---")
        
        menu = st.radio(
            "Navegación",
            ["📊 Dashboard", " Consulta RAG", "📈 Gráficos", "📄 Reportes"],
            index=0
        )
        
        st.markdown("---")
        
        # Cargar inventario
        st.subheader("📂 Gestión de Datos")
        if st.button("🔄 Cargar/Recargar Inventario"):
            cargar_inventario()
            st.success("✅ Inventario cargado correctamente")
        
        if st.session_state.inventario_df is not None:
            st.success(f"✅ {len(st.session_state.inventario_df)} productos cargados")
        
        # Inicializar RAG
        st.markdown("---")
        st.subheader(" Agente IA")
        if st.button("🚀 Inicializar Agente RAG"):
            inicializar_rag()
        
        if st.session_state.rag_agent is not None:
            st.success("✅ Agente RAG activo")
        
        st.markdown("---")
        st.markdown("""
        ### ℹ️ Información
        - **Versión**: 1.0.0
        - **Tecnología**: Streamlit + RAG
        - **Desarrollado**: 2026
        """)
    
    # Contenido principal según el menú seleccionado
    if st.session_state.inventario_df is None:
        st.warning("️ No hay inventario cargado. Use el botón en el sidebar para cargar el inventario.")
        if st.button("🔄 Cargar Inventario Ahora"):
            cargar_inventario()
    else:
        df = st.session_state.inventario_df
        
        if menu == "📊 Dashboard":
            mostrar_dashboard(df)
        elif menu == "💬 Consulta RAG":
            mostrar_consulta_rag()
        elif menu == "📈 Gráficos":
            mostrar_graficos()
        elif menu == " Reportes":
            mostrar_reportes()

if __name__ == "__main__":
    main()